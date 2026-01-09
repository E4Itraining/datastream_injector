"""Application log generator."""

import random
import traceback
from typing import Any

from .base import BaseGenerator


class ApplicationLogGenerator(BaseGenerator):
    """Generate realistic application logs."""

    # Log levels with weights (more info/debug, fewer errors)
    LOG_LEVELS = ["DEBUG", "DEBUG", "INFO", "INFO", "INFO", "INFO", "WARN", "WARN", "ERROR", "FATAL"]

    # Application names
    APPLICATIONS = [
        "payment-service", "user-service", "order-service", "inventory-service",
        "notification-service", "auth-service", "api-gateway", "search-service",
    ]

    # Logger names
    LOGGERS = [
        "com.app.controller.UserController",
        "com.app.service.PaymentService",
        "com.app.repository.OrderRepository",
        "com.app.util.CacheManager",
        "com.app.config.DatabaseConfig",
        "com.app.security.AuthFilter",
        "com.app.integration.ExternalApiClient",
    ]

    # Message templates by log level
    MESSAGE_TEMPLATES = {
        "DEBUG": [
            "Entering method {method} with params: {params}",
            "Cache lookup for key: {cache_key}",
            "Database query executed in {duration}ms",
            "Request headers: {headers}",
            "Serializing object of type {type}",
        ],
        "INFO": [
            "User {user_id} successfully logged in",
            "Order {order_id} created with total ${amount}",
            "Payment processed for transaction {tx_id}",
            "Email notification sent to {email}",
            "Cache refreshed for {cache_key}, {count} items loaded",
            "Health check passed - all services healthy",
            "Scheduled job {job_name} completed successfully",
            "API request completed: {method} {path} - {status}",
        ],
        "WARN": [
            "Slow query detected: {query} took {duration}ms",
            "Rate limit approaching for client {client_id}: {current}/{limit}",
            "Retry attempt {attempt} for operation {operation}",
            "Deprecated API endpoint called: {endpoint}",
            "Cache miss for frequently accessed key: {cache_key}",
            "Connection pool running low: {available}/{total} connections",
        ],
        "ERROR": [
            "Failed to process payment for order {order_id}: {error}",
            "Database connection failed: {error}",
            "External API call failed: {service} returned {status}",
            "Validation error: {field} - {message}",
            "Authentication failed for user {user_id}: {reason}",
            "Message queue consumer error: {error}",
        ],
        "FATAL": [
            "Application startup failed: {error}",
            "Critical database connection pool exhausted",
            "Out of memory error - service shutting down",
            "Unrecoverable error in {component}: {error}",
        ],
    }

    # Error types for stack traces
    ERROR_TYPES = [
        "NullPointerException", "IllegalArgumentException", "SQLException",
        "ConnectionTimeoutException", "AuthenticationException", "ValidationException",
        "ServiceUnavailableException", "RateLimitExceededException",
    ]

    # Environments
    ENVIRONMENTS = ["production", "staging", "development"]

    # Kubernetes-like metadata
    K8S_NAMESPACES = ["default", "production", "staging", "monitoring"]

    @property
    def name(self) -> str:
        return "application_logs"

    def _generate_stack_trace(self, error_type: str) -> str:
        """Generate a fake stack trace."""
        frames = [
            f"{error_type}: Something went wrong",
            "\tat com.app.service.ProcessingService.process(ProcessingService.java:142)",
            "\tat com.app.controller.ApiController.handleRequest(ApiController.java:87)",
            "\tat com.app.filter.AuthFilter.doFilter(AuthFilter.java:53)",
            "\tat org.springframework.web.servlet.DispatcherServlet.doDispatch(DispatcherServlet.java:1067)",
        ]
        return "\n".join(frames[:random.randint(3, 5)])

    def _format_message(self, level: str) -> tuple[str, str | None]:
        """Generate a message for the given log level."""
        templates = self.MESSAGE_TEMPLATES.get(level, self.MESSAGE_TEMPLATES["INFO"])
        template = random.choice(templates)

        message = template.format(
            method=random.choice(["getUserById", "createOrder", "processPayment", "validateToken"]),
            params=f"id={random.randint(1, 10000)}",
            cache_key=f"user:{random.randint(1, 10000)}",
            duration=random.randint(10, 5000),
            headers="Content-Type=application/json",
            type=random.choice(["User", "Order", "Payment", "Product"]),
            user_id=f"USR-{random.randint(10000, 99999)}",
            order_id=f"ORD-{random.randint(100000, 999999)}",
            amount=f"{random.randint(10, 1000)}.{random.randint(0, 99):02d}",
            tx_id=f"TXN-{random.randint(1000000, 9999999)}",
            email=f"user{random.randint(1, 1000)}@example.com",
            count=random.randint(100, 10000),
            job_name=random.choice(["cleanup", "sync", "report", "backup"]),
            path=random.choice(["/api/users", "/api/orders", "/api/products"]),
            status=random.choice([200, 201, 204]),
            query="SELECT * FROM orders WHERE...",
            client_id=f"CLIENT-{random.randint(100, 999)}",
            current=random.randint(80, 95),
            limit=100,
            attempt=random.randint(1, 3),
            operation=random.choice(["database_write", "api_call", "cache_refresh"]),
            endpoint="/api/v1/legacy/users",
            available=random.randint(1, 5),
            total=20,
            error=random.choice(self.ERROR_TYPES),
            service=random.choice(["payment-gateway", "email-service", "sms-provider"]),
            field=random.choice(["email", "phone", "address"]),
            reason=random.choice(["invalid_token", "expired_session", "wrong_password"]),
            component=random.choice(["DatabasePool", "CacheManager", "MessageBroker"]),
        )

        stack_trace = None
        if level in ["ERROR", "FATAL"] and random.random() > 0.3:
            stack_trace = self._generate_stack_trace(random.choice(self.ERROR_TYPES))

        return message, stack_trace

    def generate(self) -> dict[str, Any]:
        """Generate an application log event."""
        doc = self._base_document()

        level = random.choice(self.LOG_LEVELS)
        app_name = random.choice(self.APPLICATIONS)
        message, stack_trace = self._format_message(level)
        environment = random.choice(self.ENVIRONMENTS)

        doc.update({
            "log": {
                "level": level.lower(),
                "logger": random.choice(self.LOGGERS),
            },
            "message": message,
            "service": {
                "name": app_name,
                "version": f"{random.randint(1, 3)}.{random.randint(0, 9)}.{random.randint(0, 99)}",
                "environment": environment,
                "type": "application",
            },
            "host": {
                "hostname": f"{app_name}-{random.randint(1, 5)}-{random.choice(['abc', 'def', 'ghi'])}{random.randint(10, 99)}",
            },
            "kubernetes": {
                "namespace": random.choice(self.K8S_NAMESPACES),
                "pod": {
                    "name": f"{app_name}-{random.randint(1000000000, 9999999999)}-{random.choice(['abcde', 'fghij', 'klmno'])}",
                },
                "container": {
                    "name": app_name,
                },
                "labels": {
                    "app": app_name,
                    "version": "v1",
                },
            },
            "event": {
                **doc["event"],
                "category": ["application"],
                "type": ["info"] if level in ["DEBUG", "INFO"] else ["error"],
                "outcome": "success" if level in ["DEBUG", "INFO"] else "failure",
            },
            "trace": {
                "id": f"{random.randint(0, 0xFFFFFFFFFFFFFFFF):016x}",
            },
            "span": {
                "id": f"{random.randint(0, 0xFFFFFFFF):08x}",
            },
            "transaction": {
                "id": f"{random.randint(0, 0xFFFFFFFFFFFFFFFF):016x}",
            },
        })

        if stack_trace:
            doc["error"] = {
                "type": random.choice(self.ERROR_TYPES),
                "message": message,
                "stack_trace": stack_trace,
            }

        return doc
