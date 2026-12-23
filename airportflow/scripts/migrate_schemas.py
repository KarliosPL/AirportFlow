"""Lekki runner migracji schematow AirportFlow (status|up) bez dodatkowych tabel SQL.

Stan zastosowanych migracji jest zapisywany w plikach JSON per serwis
w katalogu <data_dir>/migrations_state/<service>.json.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
MIGRATIONS_DIR = ROOT / "db" / "migrations"
DATA_DIR = Path(os.getenv("DATA_DIR", str(ROOT / "data")))
STATE_DIR = DATA_DIR / "migrations_state"

SERVICE_KEYS: Dict[str, str] = {
    "identity-service": "identity",
    "infrastructure-service": "infrastructure",
    "flight-service": "flight",
    "allocation-service": "allocation",
    "task-service": "task",
    "personnel-service": "personnel",
    "resource-service": "resource",
}


def _state_file(service_dir_name: str) -> Path:
    return STATE_DIR / f"{service_dir_name}.json"


def _load_applied(service_dir_name: str) -> List[str]:
    path = _state_file(service_dir_name)
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("applied", []))
    except Exception:
        return []


def _save_applied(service_dir_name: str, applied: List[str]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "service": service_dir_name,
        "applied": applied,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    _state_file(service_dir_name).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _discover_migrations(service_dir_name: str) -> List[Path]:
    svc_dir = MIGRATIONS_DIR / service_dir_name
    if not svc_dir.exists():
        return []
    return sorted(svc_dir.glob("*.sql"))


def _resolve_db_url(service_key: str) -> str:
    db_mode = os.getenv("DB_MODE", "sqlite").lower()
    if db_mode == "oracle":
        schema_map = {
            "identity": "SCHEMA_IDENTITY",
            "flight": "SCHEMA_FLIGHT",
            "infrastructure": "SCHEMA_INFRA",
            "allocation": "SCHEMA_ALLOCATION",
            "task": "SCHEMA_TASK",
            "personnel": "SCHEMA_PERSONNEL",
            "resource": "SCHEMA_RESOURCE",
        }
        host = os.getenv("ORACLE_HOST", "127.0.0.1")
        port = os.getenv("ORACLE_PORT", "1521")
        service = os.getenv("ORACLE_SERVICE", "FREEPDB1")
        user = schema_map[service_key]
        password = os.getenv("ORACLE_APP_PASSWORD", "AirportFlowSvc2026!")
        return f"oracle+oracledb://{user}:{password}@{host}:{port}/?service_name={service}"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{DATA_DIR / f'{service_key}.db'}"


def cmd_status() -> int:
    for svc_dir in SERVICE_KEYS:
        applied = set(_load_applied(svc_dir))
        files = _discover_migrations(svc_dir)
        pending = [f.name for f in files if f.name not in applied]
        print(f"{svc_dir:<24} applied={len(applied)} pending={len(pending)}")
        for name in pending:
            print(f"  [pending] {name}")
    return 0


def _adapt_sql_for_mode(sql_text: str, db_mode: str) -> str:
    if db_mode == "oracle":
        return sql_text.replace("BIGINT", "NUMBER(19)").replace("TEXT", "CLOB")
    return sql_text


def cmd_up() -> int:
    db_mode = os.getenv("DB_MODE", "sqlite").lower()
    for svc_dir, svc_key in SERVICE_KEYS.items():
        applied = _load_applied(svc_dir)
        applied_set = set(applied)
        files = [f for f in _discover_migrations(svc_dir) if f.name not in applied_set]
        if not files:
            print(f"[SKIP] {svc_dir}: brak oczekujacych migracji")
            continue
        db_url = _resolve_db_url(svc_key)
        engine = create_engine(db_url, future=True)
        try:
            with engine.begin() as conn:
                for sql_file in files:
                    sql_text = _adapt_sql_for_mode(sql_file.read_text(encoding="utf-8"), db_mode)
                    for stmt in [s.strip() for s in sql_text.split(";") if s.strip()]:
                        conn.execute(text(stmt))
                    applied.append(sql_file.name)
                    print(f"[OK]   {svc_dir}: zastosowano {sql_file.name}")
            _save_applied(svc_dir, applied)
        finally:
            engine.dispose()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AirportFlow schema migration runner")
    parser.add_argument("command", choices=["status", "up"], help="Akcja migracji")
    args = parser.parse_args()
    if args.command == "status":
        return cmd_status()
    return cmd_up()


if __name__ == "__main__":
    sys.exit(main())
