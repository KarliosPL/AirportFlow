"""Konfiguracja srodowiskowa wspolna dla wszystkich mikroserwisow AirportFlow."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Dict

SCHEMA_MAP: Dict[str, str] = {
    "identity": "SCHEMA_IDENTITY",
    "flight": "SCHEMA_FLIGHT",
    "infrastructure": "SCHEMA_INFRA",
    "allocation": "SCHEMA_ALLOCATION",
    "task": "SCHEMA_TASK",
    "personnel": "SCHEMA_PERSONNEL",
    "resource": "SCHEMA_RESOURCE",
    "reporting": "SCHEMA_REPORTING",
}


def _default_service_urls() -> Dict[str, str]:
    return {
        "identity": os.getenv("IDENTITY_SERVICE_URL", "http://localhost:8001"),
        "flight": os.getenv("FLIGHT_SERVICE_URL", "http://localhost:8002"),
        "infrastructure": os.getenv("INFRASTRUCTURE_SERVICE_URL", "http://localhost:8003"),
        "allocation": os.getenv("ALLOCATION_SERVICE_URL", "http://localhost:8004"),
        "task": os.getenv("TASK_SERVICE_URL", "http://localhost:8005"),
        "personnel": os.getenv("PERSONNEL_SERVICE_URL", "http://localhost:8006"),
        "resource": os.getenv("RESOURCE_SERVICE_URL", "http://localhost:8007"),
        "reporting": os.getenv("REPORTING_SERVICE_URL", "http://localhost:8008"),
    }


@dataclass
class Settings:
    service_name: str = "airportflow-service"
    service_version: str = "1.0.0"
    db_mode: str = field(default_factory=lambda: os.getenv("DB_MODE", "sqlite").lower())
    db_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", ""))
    data_dir: str = field(default_factory=lambda: os.getenv("DATA_DIR", "data"))
    jwt_secret: str = field(
        default_factory=lambda: os.getenv(
            "JWT_SECRET", "airportflow-dev-secret-change-in-production-2026"
        )
    )
    jwt_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("JWT_EXPIRE_MINUTES", "480"))
    )
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    http_timeout_seconds: float = field(
        default_factory=lambda: float(os.getenv("HTTP_TIMEOUT_SECONDS", "4.0"))
    )
    http_retries: int = field(default_factory=lambda: int(os.getenv("HTTP_RETRIES", "2")))
    rate_limit_per_minute: int = field(
        default_factory=lambda: int(os.getenv("RATE_LIMIT_PER_MINUTE", "180"))
    )
    enable_audit_publish: bool = field(
        default_factory=lambda: os.getenv("ENABLE_AUDIT_PUBLISH", "true").lower() == "true"
    )
    cors_origins: str = field(
        default_factory=lambda: os.getenv(
            "CORS_ORIGINS",
            "http://localhost:8080,http://127.0.0.1:8080,http://localhost:8000,http://127.0.0.1:8000",
        )
    )
    main_airport_id: int = field(default_factory=lambda: int(os.getenv("MAIN_AIRPORT_ID", "1")))
    audit_log_path: str = field(default_factory=lambda: os.getenv("AUDIT_LOG_PATH", ""))
    strict_cross_service_validation: bool = field(
        default_factory=lambda: os.getenv("STRICT_CROSS_SERVICE_VALIDATION", "true").lower() == "true"
    )
    service_urls: Dict[str, str] = field(default_factory=_default_service_urls)

    @property
    def resolved_audit_log_path(self) -> str:
        if self.audit_log_path:
            return self.audit_log_path
        return os.path.join(self.data_dir, "audit_events.jsonl")

    def resolve_db_url(self, service_key: str) -> str:
        """Zwraca URL bazy danych dedykowanej dla pojedynczego mikroserwisu (NFR-16)."""
        if self.db_url:
            return self.db_url
        if self.db_mode == "oracle":
            host = os.getenv("ORACLE_HOST", "airportflow-oracle-db")
            port = os.getenv("ORACLE_PORT", "1521")
            service = os.getenv("ORACLE_SERVICE", "FREEPDB1")
            default_schema = SCHEMA_MAP.get(service_key, f"SCHEMA_{service_key.upper()}")
            schema_user = os.getenv("ORACLE_USER", default_schema)
            schema_password = os.getenv("ORACLE_APP_PASSWORD", "AirportFlowSvc2026!")
            return f"oracle+oracledb://{schema_user}:{schema_password}@{host}:{port}/?service_name={service}"
        os.makedirs(self.data_dir, exist_ok=True)
        return f"sqlite:///{os.path.join(self.data_dir, f'{service_key}.db')}"


def get_settings(service_name: str) -> Settings:
    return Settings(service_name=service_name)
