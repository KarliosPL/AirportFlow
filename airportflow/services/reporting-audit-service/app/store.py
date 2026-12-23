"""Thread-safe JSONL store for centralized audit events (no SQL table)."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from airportflow_common.logging_utils import mask_email, mask_sensitive


class AuditLogStore:
    """Append-only JSONL audit event store with thread-safe filtering and masking."""

    def __init__(self, file_path: str) -> None:
        self.file_path = file_path
        self._lock = threading.Lock()
        self._ensure_dir()

    def _ensure_dir(self) -> None:
        parent = os.path.dirname(os.path.abspath(self.file_path))
        os.makedirs(parent, exist_ok=True)

    def is_writable(self) -> bool:
        try:
            self._ensure_dir()
            parent = os.path.dirname(os.path.abspath(self.file_path))
            return os.path.isdir(parent) and os.access(parent, os.W_OK)
        except OSError:
            return False

    def _read_all_unlocked(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.file_path):
            return []
        events: List[Dict[str, Any]] = []
        with open(self.file_path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return events

    def append(
        self,
        *,
        typ_zdarzenia: str,
        zrodlo_serwisu: str,
        typ_encji: str,
        id_encji: Optional[str] = None,
        id_aktora: Optional[int] = None,
        email_aktora: Optional[str] = None,
        rola_aktora: Optional[str] = None,
        poziom: str = "INFO",
        podsumowanie: str,
        szczegoly: Optional[Dict[str, Any]] = None,
        szczegoly_json: Optional[str] = None,
        utworzono_at: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        safe_email = mask_email(email_aktora) if email_aktora else None
        if szczegoly is not None:
            safe_details = mask_sensitive(szczegoly)
            details_str = json.dumps(safe_details, ensure_ascii=False)
        elif szczegoly_json is not None:
            try:
                parsed = json.loads(szczegoly_json)
                details_str = json.dumps(mask_sensitive(parsed), ensure_ascii=False)
            except json.JSONDecodeError:
                details_str = json.dumps({"raw": str(mask_sensitive(szczegoly_json))}, ensure_ascii=False)
        else:
            details_str = json.dumps({}, ensure_ascii=False)

        ts = utworzono_at or datetime.now(timezone.utc)
        if isinstance(ts, datetime):
            ts_iso = ts.isoformat()
        else:
            ts_iso = str(ts)

        with self._lock:
            self._ensure_dir()
            existing = self._read_all_unlocked()
            next_id = max((int(e.get("id_zdarzenia", 0)) for e in existing), default=0) + 1
            record: Dict[str, Any] = {
                "id_zdarzenia": next_id,
                "typ_zdarzenia": typ_zdarzenia,
                "zrodlo_serwisu": zrodlo_serwisu,
                "typ_encji": typ_encji,
                "id_encji": str(id_encji) if id_encji is not None else None,
                "id_aktora": id_aktora,
                "email_aktora": safe_email,
                "rola_aktora": rola_aktora,
                "poziom": str(poziom).upper(),
                "podsumowanie": podsumowanie,
                "szczegoly_json": details_str,
                "utworzono_at": ts_iso,
            }
            with open(self.file_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                fh.flush()
            return record

    def list_events(
        self,
        *,
        source_service: Optional[str] = None,
        severity: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        with self._lock:
            events = self._read_all_unlocked()

        sev = severity.upper() if severity else None
        filtered: List[Dict[str, Any]] = []
        for e in events:
            if source_service and e.get("zrodlo_serwisu") != source_service:
                continue
            if sev and str(e.get("poziom", "")).upper() != sev:
                continue
            if event_type and e.get("typ_zdarzenia") != event_type:
                continue
            filtered.append(e)

        filtered.sort(key=lambda e: str(e.get("utworzono_at", "")), reverse=True)
        return filtered[:limit]

    def count(self) -> int:
        with self._lock:
            return len(self._read_all_unlocked())

    def count_warnings_and_errors(self) -> int:
        with self._lock:
            events = self._read_all_unlocked()
        return sum(1 for e in events if str(e.get("poziom", "")).upper() in {"WARNING", "ERROR"})
