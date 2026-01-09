"""Base class for all log generators."""

import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any


class BaseGenerator(ABC):
    """Abstract base class for log generators."""

    def __init__(self, index_name: str):
        """
        Initialize the generator.

        Args:
            index_name: The Elasticsearch index name for this generator.
        """
        self.index_name = index_name
        self.events_generated = 0

    @abstractmethod
    def generate(self) -> dict[str, Any]:
        """
        Generate a single log event.

        Returns:
            A dictionary containing the log event data.
        """
        pass

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the generator name."""
        pass

    def _base_document(self) -> dict[str, Any]:
        """Create a base document with common fields."""
        return {
            "@timestamp": datetime.now(timezone.utc).isoformat(),
            "event": {
                "id": str(uuid.uuid4()),
                "created": datetime.now(timezone.utc).isoformat(),
            },
            "ecs": {"version": "8.0.0"},
        }

    def generate_batch(self, count: int) -> list[dict[str, Any]]:
        """
        Generate a batch of log events.

        Args:
            count: Number of events to generate.

        Returns:
            A list of log event dictionaries.
        """
        events = []
        for _ in range(count):
            event = self.generate()
            self.events_generated += 1
            events.append(event)
        return events
