"""Command-line interface for the log injector."""

import argparse
import logging
import signal
import sys
from pathlib import Path

import yaml

from .elastic import ElasticsearchClient
from .injector import LogInjector
from .monitoring import MonitoringDashboard, StatsCollector


def setup_logging(verbose: bool = False):
    """Configure logging."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )
    # Suppress noisy loggers
    logging.getLogger("elasticsearch").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def load_config(config_path: str) -> dict:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(path) as f:
        return yaml.safe_load(f)


def create_es_client(config: dict, args: argparse.Namespace) -> ElasticsearchClient:
    """Create Elasticsearch client from config and CLI args."""
    es_config = config.get("elasticsearch", {})

    # CLI args override config file
    hosts = args.hosts or es_config.get("hosts", ["https://localhost:9200"])
    if isinstance(hosts, str):
        hosts = [hosts]

    return ElasticsearchClient(
        hosts=hosts,
        username=args.username or es_config.get("username"),
        password=args.password or es_config.get("password"),
        api_key=args.api_key or es_config.get("api_key"),
        ca_certs=args.ca_certs or es_config.get("ca_certs"),
        verify_certs=es_config.get("verify_certs", True) if not args.insecure else False,
        ssl_show_warn=es_config.get("ssl_show_warn", True),
    )


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Elasticsearch Log Injector - Inject various log types with real-time monitoring",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with default config
  python -m src.cli

  # Custom Elasticsearch host
  python -m src.cli --hosts https://elastic:9200

  # With authentication
  python -m src.cli --username elastic --password secret

  # Run for specific duration
  python -m src.cli --duration 300

  # Generate specific number of events
  python -m src.cli --count 10000

  # Custom rate limit
  python -m src.cli --rate 500

  # Disable specific generators
  python -m src.cli --disable web_logs --disable metrics

  # Non-interactive mode (no dashboard)
  python -m src.cli --no-monitor
        """,
    )

    # Elasticsearch connection
    es_group = parser.add_argument_group("Elasticsearch Connection")
    es_group.add_argument(
        "--hosts",
        nargs="+",
        help="Elasticsearch hosts (default: https://localhost:9200)",
    )
    es_group.add_argument(
        "--username", "-u",
        help="Elasticsearch username",
    )
    es_group.add_argument(
        "--password", "-p",
        help="Elasticsearch password",
    )
    es_group.add_argument(
        "--api-key",
        help="Elasticsearch API key",
    )
    es_group.add_argument(
        "--ca-certs",
        help="Path to CA certificates",
    )
    es_group.add_argument(
        "--insecure", "-k",
        action="store_true",
        help="Disable SSL certificate verification",
    )

    # Injection settings
    inject_group = parser.add_argument_group("Injection Settings")
    inject_group.add_argument(
        "--duration", "-d",
        type=int,
        help="Run for specified duration in seconds",
    )
    inject_group.add_argument(
        "--count", "-n",
        type=int,
        help="Stop after generating specified number of events",
    )
    inject_group.add_argument(
        "--rate", "-r",
        type=int,
        help="Events per second rate limit (0 = unlimited)",
    )
    inject_group.add_argument(
        "--batch-size", "-b",
        type=int,
        default=50,
        help="Batch size for bulk indexing (default: 50)",
    )
    inject_group.add_argument(
        "--disable",
        action="append",
        choices=["web_logs", "system_logs", "security_logs", "application_logs", "metrics"],
        help="Disable specific generators",
    )

    # Monitoring
    monitor_group = parser.add_argument_group("Monitoring")
    monitor_group.add_argument(
        "--no-monitor",
        action="store_true",
        help="Disable real-time monitoring dashboard",
    )
    monitor_group.add_argument(
        "--refresh",
        type=float,
        default=1.0,
        help="Dashboard refresh interval in seconds (default: 1.0)",
    )

    # General
    parser.add_argument(
        "--config", "-c",
        default="config/settings.yaml",
        help="Path to configuration file (default: config/settings.yaml)",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output",
    )

    return parser.parse_args()


def main():
    """Main entry point."""
    args = parse_args()
    setup_logging(args.verbose)

    logger = logging.getLogger(__name__)

    # Load configuration
    try:
        config = load_config(args.config)
    except FileNotFoundError:
        logger.warning(f"Config file not found: {args.config}, using defaults")
        config = {}

    # Apply CLI overrides to config
    if args.rate is not None:
        config.setdefault("injection", {})["rate_limit"] = args.rate
    if args.batch_size:
        config.setdefault("injection", {})["batch_size"] = args.batch_size

    # Disable specified generators
    if args.disable:
        config.setdefault("injection", {}).setdefault("generators", {})
        for gen_name in args.disable:
            config["injection"]["generators"][gen_name] = False

    # Create components
    es_client = create_es_client(config, args)
    stats_collector = StatsCollector(
        history_length=config.get("monitoring", {}).get("history_length", 60)
    )
    injector = LogInjector(es_client, config, stats_collector)

    # Create dashboard if monitoring enabled
    dashboard = None
    if not args.no_monitor:
        dashboard = MonitoringDashboard(
            stats_collector,
            refresh_interval=args.refresh,
        )

    # Signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info("Received shutdown signal")
        injector.stop()
        if dashboard:
            dashboard.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    try:
        # Start injection
        if dashboard:
            dashboard.start()

        injector.start(duration=args.duration, event_count=args.count)

        # If no limits specified, run until interrupted
        if not args.duration and not args.count:
            logger.info("Running until interrupted (Ctrl+C to stop)")
            while injector.is_running:
                try:
                    signal.pause()
                except AttributeError:
                    # Windows doesn't have signal.pause()
                    import time
                    time.sleep(1)

    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.error(f"Error: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    finally:
        injector.stop()
        if dashboard:
            dashboard.stop()
            dashboard.print_final_stats()


if __name__ == "__main__":
    main()
