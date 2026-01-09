"""System metrics generator."""

import random
from typing import Any

from .base import BaseGenerator


class MetricsGenerator(BaseGenerator):
    """Generate realistic system metrics."""

    # Metric types
    METRIC_TYPES = ["gauge", "counter", "histogram"]

    # Hostnames
    HOSTNAMES = ["server-01", "server-02", "server-03", "db-01", "db-02", "cache-01", "web-01", "web-02"]

    # Services
    SERVICES = ["nginx", "postgresql", "redis", "elasticsearch", "prometheus", "grafana", "docker", "kubelet"]

    @property
    def name(self) -> str:
        return "metrics"

    def _generate_cpu_metrics(self, hostname: str) -> dict[str, Any]:
        """Generate CPU metrics."""
        return {
            "system": {
                "cpu": {
                    "total": {
                        "pct": random.uniform(0.05, 0.95),
                    },
                    "user": {
                        "pct": random.uniform(0.01, 0.60),
                    },
                    "system": {
                        "pct": random.uniform(0.01, 0.30),
                    },
                    "idle": {
                        "pct": random.uniform(0.05, 0.90),
                    },
                    "iowait": {
                        "pct": random.uniform(0.0, 0.15),
                    },
                    "cores": random.choice([4, 8, 16, 32]),
                },
            },
            "metricset": {
                "name": "cpu",
                "module": "system",
            },
        }

    def _generate_memory_metrics(self, hostname: str) -> dict[str, Any]:
        """Generate memory metrics."""
        total_bytes = random.choice([8, 16, 32, 64]) * 1024 * 1024 * 1024  # GB to bytes
        used_pct = random.uniform(0.30, 0.90)
        used_bytes = int(total_bytes * used_pct)

        return {
            "system": {
                "memory": {
                    "total": total_bytes,
                    "used": {
                        "bytes": used_bytes,
                        "pct": used_pct,
                    },
                    "free": total_bytes - used_bytes,
                    "cached": int(total_bytes * random.uniform(0.1, 0.3)),
                    "swap": {
                        "total": total_bytes // 2,
                        "used": {
                            "bytes": int(total_bytes // 2 * random.uniform(0, 0.3)),
                            "pct": random.uniform(0, 0.3),
                        },
                    },
                },
            },
            "metricset": {
                "name": "memory",
                "module": "system",
            },
        }

    def _generate_disk_metrics(self, hostname: str) -> dict[str, Any]:
        """Generate disk I/O metrics."""
        return {
            "system": {
                "diskio": {
                    "name": random.choice(["sda", "sdb", "nvme0n1"]),
                    "read": {
                        "bytes": random.randint(1000000, 100000000),
                        "count": random.randint(100, 10000),
                    },
                    "write": {
                        "bytes": random.randint(1000000, 50000000),
                        "count": random.randint(100, 5000),
                    },
                    "io": {
                        "time": random.randint(10, 1000),
                    },
                },
                "filesystem": {
                    "mount_point": random.choice(["/", "/var", "/data", "/tmp"]),
                    "total": 500 * 1024 * 1024 * 1024,
                    "used": {
                        "bytes": random.randint(50, 400) * 1024 * 1024 * 1024,
                        "pct": random.uniform(0.1, 0.85),
                    },
                    "available": random.randint(50, 400) * 1024 * 1024 * 1024,
                },
            },
            "metricset": {
                "name": "diskio",
                "module": "system",
            },
        }

    def _generate_network_metrics(self, hostname: str) -> dict[str, Any]:
        """Generate network metrics."""
        return {
            "system": {
                "network": {
                    "name": random.choice(["eth0", "ens192", "enp0s3"]),
                    "in": {
                        "bytes": random.randint(1000000, 1000000000),
                        "packets": random.randint(1000, 1000000),
                        "errors": random.randint(0, 10),
                        "dropped": random.randint(0, 5),
                    },
                    "out": {
                        "bytes": random.randint(1000000, 500000000),
                        "packets": random.randint(1000, 500000),
                        "errors": random.randint(0, 5),
                        "dropped": random.randint(0, 2),
                    },
                },
            },
            "metricset": {
                "name": "network",
                "module": "system",
            },
        }

    def _generate_process_metrics(self, hostname: str) -> dict[str, Any]:
        """Generate process metrics."""
        service = random.choice(self.SERVICES)
        return {
            "system": {
                "process": {
                    "name": service,
                    "pid": random.randint(1000, 65535),
                    "cpu": {
                        "total": {
                            "pct": random.uniform(0.01, 0.50),
                        },
                    },
                    "memory": {
                        "rss": {
                            "bytes": random.randint(10000000, 2000000000),
                            "pct": random.uniform(0.01, 0.20),
                        },
                    },
                    "fd": {
                        "open": random.randint(10, 1000),
                        "limit": {
                            "soft": 65535,
                            "hard": 65535,
                        },
                    },
                    "state": random.choice(["running", "sleeping"]),
                },
            },
            "metricset": {
                "name": "process",
                "module": "system",
            },
            "service": {
                "name": service,
            },
        }

    def _generate_container_metrics(self, hostname: str) -> dict[str, Any]:
        """Generate container/docker metrics."""
        container_name = f"{random.choice(self.SERVICES)}-{random.randint(1, 5)}"
        return {
            "docker": {
                "container": {
                    "id": f"{random.randint(0, 0xFFFFFFFFFFFFFFFF):016x}",
                    "name": container_name,
                    "status": random.choice(["running", "running", "running", "paused"]),
                    "cpu": {
                        "total": {
                            "pct": random.uniform(0.01, 0.80),
                        },
                    },
                    "memory": {
                        "usage": random.randint(10000000, 2000000000),
                        "limit": 4 * 1024 * 1024 * 1024,
                        "pct": random.uniform(0.05, 0.80),
                    },
                    "network": {
                        "in": {
                            "bytes": random.randint(100000, 100000000),
                        },
                        "out": {
                            "bytes": random.randint(100000, 50000000),
                        },
                    },
                },
            },
            "metricset": {
                "name": "container",
                "module": "docker",
            },
        }

    def generate(self) -> dict[str, Any]:
        """Generate a metrics event."""
        doc = self._base_document()

        hostname = random.choice(self.HOSTNAMES)

        # Randomly select which metric type to generate
        metric_generators = [
            self._generate_cpu_metrics,
            self._generate_memory_metrics,
            self._generate_disk_metrics,
            self._generate_network_metrics,
            self._generate_process_metrics,
            self._generate_container_metrics,
        ]

        metric_data = random.choice(metric_generators)(hostname)

        doc.update({
            "host": {
                "hostname": hostname,
                "name": hostname,
                "os": {
                    "family": "linux",
                },
            },
            "event": {
                **doc["event"],
                "category": ["host"],
                "type": ["info"],
                "module": metric_data.get("metricset", {}).get("module", "system"),
                "dataset": f"{metric_data.get('metricset', {}).get('module', 'system')}.{metric_data.get('metricset', {}).get('name', 'unknown')}",
            },
            **metric_data,
        })

        return doc
