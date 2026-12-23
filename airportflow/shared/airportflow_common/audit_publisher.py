"""Lekki publikator zdarzen domenowych i audytowych do reporting-audit-service."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from .config import Settings
from .logging_utils import mask_email, mask_sensitive
from .security import get_internal_service_token


class AuditPublisher:
    """Wysyla zdarzenia audytowe w modelu lekkiej szyny zdarzen (HTTP JSON, retry + spool JSONL)."""

    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger
        self.reporting_url = settings.service_urls["reporting"].rstrip("/")
        self.spool_path = Path(settings.data_dir) / "audit_spool.jsonl"

    def _append_spool(self, payload: Dict[str, Any]) -> None:
        try:
            os.makedirs(self.settings.data_dir, exist_ok=True)
            with self.spool_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        except Exception as exc:
            self.logger.warning(
                "Nie udalo sie zapisac zdarzenia do lokalnego spoola audytu",
                extra={"extra_data": {"error": str(exc)}},
            )

    async def _send_with_retry(
        self,
        client: httpx.AsyncClient,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        attempts: int = 2,
    ) -> bool:
        for attempt in range(attempts):
            try:
                resp = await client.post(
                    f"{self.reporting_url}/api/v1/audit/events",
                    json=payload,
                    headers=headers,
                )
                if resp.status_code < 300:
                    return True
                if resp.status_code < 500:
                    return False
            except Exception as exc:
                if attempt == attempts - 1:
                    self.logger.warning(
                        "Nie udalo sie wyslac zdarzenia audytowego",
                        extra={"extra_data": {"event_type": payload.get("event_type"), "error": str(exc)}},
                    )
            if attempt < attempts - 1:
                await asyncio.sleep(0.1 * (2 ** attempt))
        return False

    async def _flush_spool(self, client: httpx.AsyncClient, headers: Dict[str, str]) -> None:
        if not self.spool_path.exists():
            return
        try:
            lines = [ln.strip() for ln in self.spool_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        except Exception:
            return
        if not lines:
            return

        remaining: List[str] = []
        for idx, line in enumerate(lines):
            try:
                item = json.loads(line)
            except Exception:
                continue
            ok = await self._send_with_retry(client, item, headers, attempts=1)
            if not ok:
                remaining.extend(lines[idx:])
                break

        try:
            if remaining:
                self.spool_path.write_text("\n".join(remaining) + "\n", encoding="utf-8")
            else:
                self.spool_path.unlink(missing_ok=True)
        except Exception:
            pass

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

        actor_email = actor.get("email") if actor else None
        payload = {
            "event_type": event_type,
            "source_service": self.settings.service_name,
            "entity_type": entity_type,
            "entity_id": str(entity_id) if entity_id is not None else None,
            "actor_id": int(actor["sub"]) if actor and str(actor.get("sub", "")).isdigit() else None,
            "actor_email": mask_email(actor_email) if isinstance(actor_email, str) else actor_email,
            "actor_role": actor.get("role") if actor else None,
            "severity": severity,
            "summary": summary,
            "details": mask_sensitive(details or {}),
        }
        headers = {"X-Internal-Token": get_internal_service_token()}
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                sent = await self._send_with_retry(client, payload, headers, attempts=2)
                if sent:
                    await self._flush_spool(client, headers)
                    return True
        except Exception as exc:
            # Awaria audytu nie powinna blokowac kluczowej operacji lotniczej (izolacja awarii)
            self.logger.warning(
                "Nie udalo sie wyslac zdarzenia audytowego",
                extra={"extra_data": {"event_type": event_type, "error": str(exc)}},
            )
        self._append_spool(payload)
        return False
