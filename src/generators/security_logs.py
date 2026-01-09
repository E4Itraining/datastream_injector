"""Security event log generator."""

import random
from typing import Any

from .base import BaseGenerator


class SecurityLogGenerator(BaseGenerator):
    """Generate realistic security/audit events."""

    # Event types with severity implications
    EVENT_TYPES = [
        ("authentication", "success", "info"),
        ("authentication", "failure", "warning"),
        ("authentication", "failure", "warning"),
        ("authorization", "success", "info"),
        ("authorization", "denied", "warning"),
        ("file_access", "success", "info"),
        ("file_access", "denied", "warning"),
        ("network", "allowed", "info"),
        ("network", "blocked", "warning"),
        ("network", "blocked", "warning"),
        ("intrusion_detection", "alert", "critical"),
        ("malware", "detected", "critical"),
        ("vulnerability", "scan", "info"),
        ("policy", "violation", "error"),
        ("privilege_escalation", "attempt", "critical"),
    ]

    # Users
    USERS = ["admin", "jdoe", "asmith", "root", "service_account", "backup_user", "deploy", "guest"]

    # Source applications
    APPLICATIONS = ["sshd", "sudo", "pam", "firewall", "ids", "antivirus", "audit", "ldap", "kerberos"]

    # Actions
    ACTIONS = {
        "authentication": ["login", "logout", "password_change", "mfa_verify", "token_refresh"],
        "authorization": ["access_granted", "access_denied", "role_assigned", "permission_check"],
        "file_access": ["read", "write", "delete", "modify", "execute"],
        "network": ["connection", "packet_filter", "port_scan", "dns_query"],
        "intrusion_detection": ["signature_match", "anomaly_detected", "brute_force", "sql_injection"],
        "malware": ["quarantine", "clean", "block", "scan_complete"],
        "vulnerability": ["scan_started", "scan_complete", "vulnerability_found"],
        "policy": ["password_policy", "access_policy", "network_policy"],
        "privilege_escalation": ["sudo", "setuid", "capability_change"],
    }

    # Risk scores
    RISK_LEVELS = ["low", "medium", "high", "critical"]

    # Hostnames
    HOSTNAMES = ["sec-01", "auth-01", "firewall-01", "ids-01", "workstation-001", "server-db-01"]

    @property
    def name(self) -> str:
        return "security_logs"

    def _generate_ip(self, internal: bool = False) -> str:
        """Generate a random IP address."""
        if internal:
            return f"10.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
        return f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"

    def generate(self) -> dict[str, Any]:
        """Generate a security event."""
        doc = self._base_document()

        category, outcome_type, severity = random.choice(self.EVENT_TYPES)
        action = random.choice(self.ACTIONS.get(category, ["unknown"]))
        user = random.choice(self.USERS)
        hostname = random.choice(self.HOSTNAMES)

        # Determine risk level based on severity
        if severity == "critical":
            risk_score = random.randint(80, 100)
            risk_level = "critical"
        elif severity == "error":
            risk_score = random.randint(60, 79)
            risk_level = "high"
        elif severity == "warning":
            risk_score = random.randint(30, 59)
            risk_level = "medium"
        else:
            risk_score = random.randint(0, 29)
            risk_level = "low"

        doc.update({
            "event": {
                **doc["event"],
                "category": ["security", category],
                "type": [action],
                "outcome": "success" if outcome_type == "success" else "failure",
                "action": action,
                "severity": severity,
                "risk_score": risk_score,
            },
            "log": {
                "level": severity,
            },
            "user": {
                "name": user,
                "id": str(random.randint(1000, 9999)),
                "domain": "CORP" if random.random() > 0.3 else "LOCAL",
                "roles": random.sample(["admin", "user", "operator", "auditor"], k=random.randint(1, 2)),
            },
            "source": {
                "ip": self._generate_ip(internal=random.random() > 0.3),
                "port": random.randint(1024, 65535),
                "geo": {
                    "country_iso_code": random.choice(["US", "GB", "DE", "CN", "RU", "BR", "IN"]),
                },
            },
            "destination": {
                "ip": self._generate_ip(internal=True),
                "port": random.choice([22, 443, 3389, 5432, 3306, 8080]),
            },
            "host": {
                "hostname": hostname,
                "name": hostname,
            },
            "process": {
                "name": random.choice(self.APPLICATIONS),
                "pid": random.randint(1000, 65535),
            },
            "threat": {
                "indicator": {
                    "type": category,
                },
                "tactic": {
                    "name": random.choice(["Initial Access", "Persistence", "Privilege Escalation", "Defense Evasion", "Credential Access"]),
                },
            },
            "rule": {
                "name": f"{category}_{action}_rule",
                "id": f"RULE-{random.randint(1000, 9999)}",
                "category": category,
            },
            "risk": {
                "score": risk_score,
                "level": risk_level,
            },
            "message": f"Security event: {category} - {action} by user {user} from {hostname}",
        })

        return doc
