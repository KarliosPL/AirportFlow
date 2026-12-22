"""Lekki publikator zdarzen domenowych i audytowych do reporting-audit-service."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

import httpx

from .config import Settings
from .logging_utils import mask_sensitive
from .security import get_internal_service_token


class AuditPublisher:
    """Wysyla zdarzenia audytowe w modelu lekkiej szyny zdarzen (HTTP JSON, non-blocking)."""

    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger
        self.reporting_url = settings.service_urls["reporting"].rstrip("/")

    async def publish(
        self,
        *,
        event_type: str,
        entity_type: str,
        entity_id: Optional[Any],
        summary: str,
        actor: Optional[Dict[str, Any]] = None,
        severity: str = "INFO",
        details: Optional[Dict[str, Any]] = None,
    ) -> bool:
        if not self.settings.enable_audit_publish:
            return False

        payload = {
            "event_type": event_type,
            "source_service": self.settings.service_name,
            "entity_type": entity_type,
            "entity_id": str(entity_id) if entity_id is not None else None,
            "actor_id": int(actor["sub"]) if actor and str(actor.get("sub", "")).isdigit() else None,
            "actor_email": actor.get("email") if actor else None,
            "actor_role": actor.get("role") if actor else None,
            "severity": severity,
            "summary": summary,
            "details": mask_sensitive(details or {}),
        }
        headers = {"X-Internal-Token": get_internal_service_token()}
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.post(
                    f"{self.reporting_url}/api/v1/audit/events",
                    json=payload,
                    headers=headers,
                )
            return resp.status_code < 300
        except Exception as exc:
            # Awaria audytu nie powinna blokowac kluczowej operacji lotniczej (izolacja awarii)
            self.logger.warning(
                "Nie udalo sie wyslac zdarzenia audytowego",
                extra={"extra_data": {"event_type": event_type, "error": str(exc)}},
            )
            return False
