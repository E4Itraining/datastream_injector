"""Web/HTTP log generator."""

import random
from typing import Any

from .base import BaseGenerator


class WebLogGenerator(BaseGenerator):
    """Generate realistic web server access logs."""

    # Common HTTP methods with weights
    HTTP_METHODS = ["GET", "GET", "GET", "GET", "POST", "POST", "PUT", "DELETE", "PATCH", "HEAD"]

    # Common HTTP status codes with weights
    HTTP_STATUS_CODES = [200, 200, 200, 200, 200, 201, 204, 301, 302, 304, 400, 401, 403, 404, 404, 500, 502, 503]

    # Common user agents
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/120.0.0.0 Mobile Safari/537.36",
        "curl/8.4.0",
        "python-requests/2.31.0",
        "PostmanRuntime/7.35.0",
    ]

    # Common URL paths
    URL_PATHS = [
        "/", "/api/v1/users", "/api/v1/products", "/api/v1/orders", "/api/v1/auth/login",
        "/api/v1/auth/logout", "/api/v1/search", "/api/v2/data", "/health", "/metrics",
        "/static/js/app.js", "/static/css/main.css", "/images/logo.png", "/favicon.ico",
        "/api/v1/users/{id}", "/api/v1/products/{id}", "/api/v1/orders/{id}",
        "/dashboard", "/settings", "/profile", "/admin", "/reports",
    ]

    # Common referrers
    REFERRERS = [
        "-", "https://www.google.com/", "https://www.bing.com/", "https://github.com/",
        "https://example.com/", "https://app.example.com/dashboard", "direct",
    ]

    # Server hostnames
    SERVERS = ["web-01", "web-02", "web-03", "api-01", "api-02"]

    @property
    def name(self) -> str:
        return "web_logs"

    def _generate_ip(self) -> str:
        """Generate a random IP address."""
        if random.random() < 0.1:  # 10% internal IPs
            return f"10.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        return f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    def generate(self) -> dict[str, Any]:
        """Generate a web access log event."""
        doc = self._base_document()

        method = random.choice(self.HTTP_METHODS)
        status_code = random.choice(self.HTTP_STATUS_CODES)
        path = random.choice(self.URL_PATHS)

        # Replace {id} placeholders with actual IDs
        if "{id}" in path:
            path = path.replace("{id}", str(random.randint(1, 10000)))

        response_time = random.expovariate(1 / 150)  # Average ~150ms
        bytes_sent = random.randint(100, 50000) if status_code < 400 else random.randint(50, 500)

        doc.update({
            "http": {
                "request": {
                    "method": method,
                    "bytes": random.randint(100, 5000) if method in ["POST", "PUT", "PATCH"] else 0,
                },
                "response": {
                    "status_code": status_code,
                    "bytes": bytes_sent,
                },
                "version": random.choice(["1.1", "2.0"]),
            },
            "url": {
                "path": path,
                "query": f"page={random.randint(1, 100)}" if random.random() < 0.3 else None,
                "domain": "api.example.com",
                "scheme": "https",
            },
            "source": {
                "ip": self._generate_ip(),
                "geo": {
                    "country_iso_code": random.choice(["US", "GB", "DE", "FR", "JP", "AU", "CA", "BR"]),
                },
            },
            "user_agent": {
                "original": random.choice(self.USER_AGENTS),
            },
            "event": {
                **doc["event"],
                "category": ["web"],
                "type": ["access"],
                "outcome": "success" if status_code < 400 else "failure",
                "duration": int(response_time * 1_000_000_000),  # nanoseconds
            },
            "server": {
                "hostname": random.choice(self.SERVERS),
            },
            "http_referrer": random.choice(self.REFERRERS),
        })

        return doc
