"""Main log injector engine."""

import logging
import queue
import threading
import time
from typing import Any

from .elastic import ElasticsearchClient
from .generators import (
    ApplicationLogGenerator,
    BaseGenerator,
    MetricsGenerator,
    SecurityLogGenerator,
    SystemLogGenerator,
    WebLogGenerator,
)
from .monitoring import MonitoringDashboard, StatsCollector


logger = logging.getLogger(__name__)


class LogInjector:
    """Main log injector that coordinates generators and indexing."""

    def __init__(
        self,
        es_client: ElasticsearchClient,
        config: dict[str, Any],
        stats_collector: StatsCollector | None = None,
    ):
        """
        Initialize the log injector.

        Args:
            es_client: Elasticsearch client instance.
            config: Configuration dictionary.
            stats_collector: Optional stats collector for monitoring.
        """
        self.es_client = es_client
        self.config = config
        self.stats = stats_collector or StatsCollector()

        # Injection settings
        injection_config = config.get("injection", {})
        self.rate_limit = injection_config.get("rate_limit", 100)
        self.batch_size = injection_config.get("batch_size", 50)
        self.flush_interval = injection_config.get("flush_interval", 5)

        # Index names
        indices_config = config.get("indices", {})
        self.index_names = {
            "web_logs": indices_config.get("web_logs", "logs-web"),
            "system_logs": indices_config.get("system_logs", "logs-system"),
            "security_logs": indices_config.get("security_logs", "logs-security"),
            "application_logs": indices_config.get("application_logs", "logs-application"),
            "metrics": indices_config.get("metrics", "metrics-system"),
        }

        # Initialize generators based on config
        self.generators: dict[str, BaseGenerator] = {}
        self._init_generators(injection_config.get("generators", {}))

        # Control flags
        self._running = False
        self._paused = False

        # Threading
        self._threads: list[threading.Thread] = []
        self._event_queue: queue.Queue = queue.Queue(maxsize=10000)
        self._stop_event = threading.Event()

    def _init_generators(self, generator_config: dict[str, bool]):
        """Initialize enabled generators."""
        generator_classes = {
            "web_logs": WebLogGenerator,
            "system_logs": SystemLogGenerator,
            "security_logs": SecurityLogGenerator,
            "application_logs": ApplicationLogGenerator,
            "metrics": MetricsGenerator,
        }

        for name, gen_class in generator_classes.items():
            if generator_config.get(name, True):  # Default to enabled
                index_name = self.index_names.get(name, f"logs-{name}")
                self.generators[name] = gen_class(index_name)
                logger.info(f"Initialized generator: {name} -> {index_name}")

    def _create_indices(self):
        """Create Elasticsearch indices if they don't exist."""
        # Base mappings for ECS compatibility
        base_mappings = {
            "properties": {
                "@timestamp": {"type": "date"},
                "message": {"type": "text"},
                "event": {
                    "properties": {
                        "id": {"type": "keyword"},
                        "category": {"type": "keyword"},
                        "type": {"type": "keyword"},
                        "outcome": {"type": "keyword"},
                        "duration": {"type": "long"},
                    }
                },
                "host": {
                    "properties": {
                        "hostname": {"type": "keyword"},
                        "name": {"type": "keyword"},
                    }
                },
                "log": {
                    "properties": {
                        "level": {"type": "keyword"},
                    }
                },
            }
        }

        base_settings = {
            "number_of_shards": 1,
            "number_of_replicas": 0,
        }

        for gen_name, generator in self.generators.items():
            self.es_client.create_index_if_not_exists(
                generator.index_name,
                mappings=base_mappings,
                settings=base_settings,
            )

    def _generator_worker(self, generator: BaseGenerator):
        """Worker thread for generating events."""
        while not self._stop_event.is_set():
            if self._paused:
                time.sleep(0.1)
                continue

            try:
                # Generate a batch of events
                events = generator.generate_batch(self.batch_size)
                self.stats.record_generation(generator.name, len(events))

                # Queue for indexing
                for event in events:
                    try:
                        self._event_queue.put(
                            (generator.name, generator.index_name, event),
                            timeout=1,
                        )
                    except queue.Full:
                        logger.warning("Event queue full, dropping event")
                        break

                # Rate limiting
                if self.rate_limit > 0:
                    sleep_time = len(events) / self.rate_limit
                    time.sleep(sleep_time)
                else:
                    time.sleep(0.01)  # Small delay to prevent CPU spinning

            except Exception as e:
                logger.error(f"Generator {generator.name} error: {e}")
                time.sleep(1)

    def _indexer_worker(self):
        """Worker thread for bulk indexing events."""
        batches: dict[str, list[dict]] = {}
        last_flush = time.time()

        while not self._stop_event.is_set() or not self._event_queue.empty():
            try:
                # Collect events from queue
                try:
                    gen_name, index_name, event = self._event_queue.get(timeout=0.5)
                    if index_name not in batches:
                        batches[index_name] = []
                    batches[index_name].append((gen_name, event))
                except queue.Empty:
                    pass

                # Check if we should flush
                should_flush = (
                    time.time() - last_flush >= self.flush_interval
                    or any(len(b) >= self.batch_size for b in batches.values())
                )

                if should_flush and batches:
                    self._flush_batches(batches)
                    batches.clear()
                    last_flush = time.time()

            except Exception as e:
                logger.error(f"Indexer error: {e}")
                time.sleep(1)

        # Final flush
        if batches:
            self._flush_batches(batches)

    def _flush_batches(self, batches: dict[str, list[tuple[str, dict]]]):
        """Flush batched events to Elasticsearch."""
        for index_name, events in batches.items():
            if not events:
                continue

            start_time = time.time()
            documents = [e[1] for e in events]
            gen_name = events[0][0]  # Use first event's generator name

            success, failed = self.es_client.bulk_index(index_name, documents)

            duration_ms = (time.time() - start_time) * 1000
            self.stats.record_indexing(gen_name, success, failed, duration_ms)

            if failed > 0:
                logger.warning(
                    f"Bulk index to {index_name}: {success} success, {failed} failed"
                )

    def _stats_updater_worker(self):
        """Worker thread for updating Elasticsearch statistics."""
        while not self._stop_event.is_set():
            try:
                # Get cluster health
                health = self.es_client.get_cluster_health()
                if health:
                    # Get index stats
                    indices_stats = {}
                    for gen_name, generator in self.generators.items():
                        idx_stats = self.es_client.get_index_stats(generator.index_name)
                        if idx_stats:
                            primaries = idx_stats.get("_all", {}).get("primaries", {})
                            indices_stats[generator.index_name] = {
                                "doc_count": primaries.get("docs", {}).get("count", 0),
                                "size_bytes": primaries.get("store", {}).get("size_in_bytes", 0),
                            }

                    self.stats.update_elasticsearch_stats(
                        connected=True,
                        cluster_name=health.get("cluster_name", ""),
                        cluster_status=health.get("status", "unknown"),
                        number_of_nodes=health.get("number_of_nodes", 0),
                        active_shards=health.get("active_shards", 0),
                        indices=indices_stats,
                    )
                else:
                    self.stats.update_elasticsearch_stats(connected=False)

            except Exception as e:
                logger.debug(f"Stats update error: {e}")
                self.stats.update_elasticsearch_stats(connected=False)

            time.sleep(2)  # Update every 2 seconds

    def start(self, duration: int | None = None, event_count: int | None = None):
        """
        Start the log injection.

        Args:
            duration: Optional duration in seconds.
            event_count: Optional maximum event count.
        """
        if self._running:
            logger.warning("Injector is already running")
            return

        logger.info("Starting log injection...")

        # Connect to Elasticsearch
        if not self.es_client.connect():
            raise RuntimeError("Failed to connect to Elasticsearch")

        # Create indices
        self._create_indices()

        # Reset state
        self._running = True
        self._stop_event.clear()
        self.stats.start()

        # Start indexer worker
        indexer_thread = threading.Thread(target=self._indexer_worker, daemon=True)
        indexer_thread.start()
        self._threads.append(indexer_thread)

        # Start generator workers
        for generator in self.generators.values():
            gen_thread = threading.Thread(
                target=self._generator_worker,
                args=(generator,),
                daemon=True,
            )
            gen_thread.start()
            self._threads.append(gen_thread)

        # Start stats updater
        stats_thread = threading.Thread(target=self._stats_updater_worker, daemon=True)
        stats_thread.start()
        self._threads.append(stats_thread)

        logger.info(f"Started {len(self.generators)} generators")

        # Wait for completion if limits specified
        if duration or event_count:
            self._wait_for_completion(duration, event_count)

    def _wait_for_completion(
        self,
        duration: int | None,
        event_count: int | None,
    ):
        """Wait for injection to complete based on limits."""
        start_time = time.time()

        while self._running:
            time.sleep(0.5)

            # Check duration limit
            if duration and (time.time() - start_time) >= duration:
                logger.info(f"Duration limit reached ({duration}s)")
                break

            # Check event count limit
            if event_count:
                stats = self.stats.get_overall_stats()
                if stats.total_events_indexed >= event_count:
                    logger.info(f"Event count limit reached ({event_count})")
                    break

        self.stop()

    def stop(self):
        """Stop the log injection."""
        if not self._running:
            return

        logger.info("Stopping log injection...")
        self._running = False
        self._stop_event.set()

        # Wait for threads to finish
        for thread in self._threads:
            thread.join(timeout=5)

        self._threads.clear()

        # Disconnect from Elasticsearch
        self.es_client.disconnect()

        logger.info("Log injection stopped")

    def pause(self):
        """Pause the injection."""
        self._paused = True
        logger.info("Injection paused")

    def resume(self):
        """Resume the injection."""
        self._paused = False
        logger.info("Injection resumed")

    @property
    def is_running(self) -> bool:
        """Check if injector is running."""
        return self._running

    @property
    def is_paused(self) -> bool:
        """Check if injector is paused."""
        return self._paused
