"""Elasticsearch v8 client wrapper."""

import logging
from typing import Any

from elasticsearch import Elasticsearch, helpers


logger = logging.getLogger(__name__)


class ElasticsearchClient:
    """Wrapper for Elasticsearch v8 client with bulk indexing support."""

    def __init__(
        self,
        hosts: list[str],
        username: str | None = None,
        password: str | None = None,
        api_key: str | None = None,
        ca_certs: str | None = None,
        verify_certs: bool = True,
        ssl_show_warn: bool = True,
    ):
        """
        Initialize the Elasticsearch client.

        Args:
            hosts: List of Elasticsearch hosts.
            username: Basic auth username.
            password: Basic auth password.
            api_key: API key for authentication.
            ca_certs: Path to CA certificates.
            verify_certs: Whether to verify SSL certificates.
            ssl_show_warn: Whether to show SSL warnings.
        """
        self.hosts = hosts
        self._client: Elasticsearch | None = None
        self._connected = False

        # Build connection kwargs
        self._conn_kwargs: dict[str, Any] = {
            "hosts": hosts,
            "verify_certs": verify_certs,
            "ssl_show_warn": ssl_show_warn,
        }

        if username and password:
            self._conn_kwargs["basic_auth"] = (username, password)
        elif api_key:
            self._conn_kwargs["api_key"] = api_key

        if ca_certs:
            self._conn_kwargs["ca_certs"] = ca_certs

    def connect(self) -> bool:
        """
        Connect to Elasticsearch cluster.

        Returns:
            True if connection successful, False otherwise.
        """
        try:
            self._client = Elasticsearch(**self._conn_kwargs)
            info = self._client.info()
            logger.info(
                f"Connected to Elasticsearch cluster: {info['cluster_name']} "
                f"(version: {info['version']['number']})"
            )
            self._connected = True
            return True
        except Exception as e:
            logger.error(f"Failed to connect to Elasticsearch: {e}")
            self._connected = False
            return False

    def disconnect(self):
        """Close the Elasticsearch connection."""
        if self._client:
            self._client.close()
            self._client = None
            self._connected = False
            logger.info("Disconnected from Elasticsearch")

    @property
    def is_connected(self) -> bool:
        """Check if client is connected."""
        return self._connected and self._client is not None

    def get_cluster_info(self) -> dict[str, Any] | None:
        """Get cluster information."""
        if not self._client:
            return None
        try:
            return self._client.info()
        except Exception as e:
            logger.error(f"Failed to get cluster info: {e}")
            return None

    def get_cluster_health(self) -> dict[str, Any] | None:
        """Get cluster health status."""
        if not self._client:
            return None
        try:
            return self._client.cluster.health()
        except Exception as e:
            logger.error(f"Failed to get cluster health: {e}")
            return None

    def create_index_if_not_exists(
        self,
        index_name: str,
        mappings: dict[str, Any] | None = None,
        settings: dict[str, Any] | None = None,
    ) -> bool:
        """
        Create an index if it doesn't exist.

        Args:
            index_name: Name of the index.
            mappings: Index mappings.
            settings: Index settings.

        Returns:
            True if index exists or was created, False on error.
        """
        if not self._client:
            return False

        try:
            if self._client.indices.exists(index=index_name):
                logger.debug(f"Index {index_name} already exists")
                return True

            body = {}
            if mappings:
                body["mappings"] = mappings
            if settings:
                body["settings"] = settings

            self._client.indices.create(index=index_name, body=body if body else None)
            logger.info(f"Created index: {index_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create index {index_name}: {e}")
            return False

    def index_document(self, index_name: str, document: dict[str, Any]) -> bool:
        """
        Index a single document.

        Args:
            index_name: Target index name.
            document: Document to index.

        Returns:
            True if successful, False otherwise.
        """
        if not self._client:
            return False

        try:
            self._client.index(index=index_name, document=document)
            return True
        except Exception as e:
            logger.error(f"Failed to index document: {e}")
            return False

    def bulk_index(
        self,
        index_name: str,
        documents: list[dict[str, Any]],
        raise_on_error: bool = False,
    ) -> tuple[int, int]:
        """
        Bulk index multiple documents.

        Args:
            index_name: Target index name.
            documents: List of documents to index.
            raise_on_error: Whether to raise exception on errors.

        Returns:
            Tuple of (successful_count, failed_count).
        """
        if not self._client or not documents:
            return 0, len(documents) if documents else 0

        actions = [
            {
                "_index": index_name,
                "_source": doc,
            }
            for doc in documents
        ]

        try:
            success, failed = helpers.bulk(
                self._client,
                actions,
                raise_on_error=raise_on_error,
                stats_only=True,
            )
            return success, failed
        except Exception as e:
            logger.error(f"Bulk indexing failed: {e}")
            return 0, len(documents)

    def get_index_stats(self, index_name: str) -> dict[str, Any] | None:
        """
        Get statistics for an index.

        Args:
            index_name: Name of the index.

        Returns:
            Index statistics or None on error.
        """
        if not self._client:
            return None

        try:
            return self._client.indices.stats(index=index_name)
        except Exception as e:
            logger.debug(f"Failed to get index stats for {index_name}: {e}")
            return None

    def get_document_count(self, index_name: str) -> int:
        """
        Get document count for an index.

        Args:
            index_name: Name of the index.

        Returns:
            Document count or 0 on error.
        """
        if not self._client:
            return 0

        try:
            result = self._client.count(index=index_name)
            return result.get("count", 0)
        except Exception:
            return 0

    def delete_index(self, index_name: str) -> bool:
        """
        Delete an index.

        Args:
            index_name: Name of the index to delete.

        Returns:
            True if successful, False otherwise.
        """
        if not self._client:
            return False

        try:
            self._client.indices.delete(index=index_name, ignore_unavailable=True)
            logger.info(f"Deleted index: {index_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete index {index_name}: {e}")
            return False
