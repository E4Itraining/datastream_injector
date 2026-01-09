"""System log generator."""

import random
from typing import Any

from .base import BaseGenerator


class SystemLogGenerator(BaseGenerator):
    """Generate realistic system/syslog events."""

    # Syslog facilities
    FACILITIES = ["kern", "user", "daemon", "auth", "syslog", "cron", "local0", "local1"]

    # Syslog severities with weights (more info/notice, fewer emergencies)
    SEVERITIES = ["info", "info", "info", "notice", "notice", "warning", "warning", "error", "critical", "alert"]

    # Common services
    SERVICES = [
        "sshd", "systemd", "kernel", "cron", "nginx", "docker", "kubelet",
        "NetworkManager", "firewalld", "auditd", "postfix", "rsyslogd",
    ]

    # Hostnames
    HOSTNAMES = ["server-01", "server-02", "server-03", "db-01", "db-02", "cache-01"]

    # Message templates by service
    MESSAGE_TEMPLATES = {
        "sshd": [
            "Accepted publickey for {user} from {ip} port {port} ssh2",
            "Failed password for {user} from {ip} port {port} ssh2",
            "Connection closed by {ip} port {port}",
            "Received disconnect from {ip} port {port}: disconnected by user",
            "Invalid user {user} from {ip} port {port}",
        ],
        "systemd": [
            "Started {service}.service",
            "Stopped {service}.service",
            "Starting {service}.service...",
            "Stopping {service}.service...",
            "Unit {service}.service entered failed state",
            "Reloading {service}.service configuration",
        ],
        "kernel": [
            "Out of memory: Kill process {pid} ({process}) score {score}",
            "CPU{cpu}: Core temperature above threshold, cpu clock throttled",
            "EXT4-fs (sda1): mounted filesystem with ordered data mode",
            "TCP: request_sock_TCP: Possible SYN flooding on port {port}",
            "[UFW BLOCK] IN=eth0 OUT= SRC={ip} DST={dest_ip} PROTO=TCP",
        ],
        "cron": [
            "({user}) CMD ({command})",
            "({user}) CMDOUT ({output})",
            "pam_unix(cron:session): session opened for user {user}",
            "pam_unix(cron:session): session closed for user {user}",
        ],
        "docker": [
            "Container {container_id} started",
            "Container {container_id} stopped",
            "Pulling image {image}",
            "Created container {container_id}",
            "Health check failed for container {container_id}",
        ],
        "nginx": [
            "worker process {pid} exited with code 0",
            "signal process started",
            "start worker process {pid}",
            "gracefully shutting down",
        ],
    }

    # Common usernames
    USERS = ["root", "admin", "ubuntu", "ec2-user", "deploy", "www-data", "nginx"]

    # Common services for systemd
    SYSTEMD_SERVICES = ["nginx", "docker", "mysql", "postgresql", "redis", "elasticsearch", "prometheus"]

    @property
    def name(self) -> str:
        return "system_logs"

    def _generate_ip(self) -> str:
        """Generate a random IP address."""
        return f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    def _format_message(self, service: str) -> str:
        """Generate a message for the given service."""
        templates = self.MESSAGE_TEMPLATES.get(service, self.MESSAGE_TEMPLATES["systemd"])
        template = random.choice(templates)

        return template.format(
            user=random.choice(self.USERS),
            ip=self._generate_ip(),
            dest_ip=f"10.0.{random.randint(0, 255)}.{random.randint(1, 254)}",
            port=random.randint(1024, 65535),
            pid=random.randint(1000, 65535),
            process=random.choice(["java", "python", "node", "ruby", "php"]),
            score=random.randint(100, 1000),
            cpu=random.randint(0, 15),
            service=random.choice(self.SYSTEMD_SERVICES),
            container_id=f"{random.randint(0, 0xFFFFFFFF):08x}",
            image=f"docker.io/library/{random.choice(['nginx', 'redis', 'postgres', 'mysql'])}:latest",
            command=random.choice(["/usr/bin/backup.sh", "/opt/scripts/cleanup.sh", "logrotate /etc/logrotate.conf"]),
            output="OK" if random.random() > 0.1 else "ERROR",
        )

    def generate(self) -> dict[str, Any]:
        """Generate a system log event."""
        doc = self._base_document()

        service = random.choice(self.SERVICES)
        severity = random.choice(self.SEVERITIES)
        facility = random.choice(self.FACILITIES)
        hostname = random.choice(self.HOSTNAMES)

        doc.update({
            "log": {
                "level": severity,
                "syslog": {
                    "facility": {
                        "name": facility,
                    },
                    "severity": {
                        "name": severity,
                    },
                    "priority": random.randint(0, 191),
                },
            },
            "host": {
                "hostname": hostname,
                "name": hostname,
                "os": {
                    "family": "linux",
                    "name": random.choice(["Ubuntu", "CentOS", "Debian", "RHEL"]),
                    "version": random.choice(["20.04", "22.04", "8", "9", "11", "12"]),
                },
            },
            "process": {
                "name": service,
                "pid": random.randint(1, 65535),
            },
            "message": self._format_message(service),
            "event": {
                **doc["event"],
                "category": ["host"],
                "type": ["info"],
                "module": "system",
                "dataset": f"system.{service}",
            },
        })

        return doc
