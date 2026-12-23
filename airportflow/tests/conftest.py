"""Pomocnicze fixture pytest ladowania izolowanych mikroserwisow AirportFlow."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict

import pytest

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"
if str(SHARED) not in sys.path:
    sys.path.insert(0, str(SHARED))


@pytest.fixture(scope="session")
def service_loader(tmp_path_factory: pytest.TempPathFactory) -> Callable[[str], Any]:
    """Laduje modul app.main wskazanego mikroserwisu z izolowana tymczasowa baza SQLite."""
    cache: Dict[str, Any] = {}
    data_dir = tmp_path_factory.mktemp("airportflow_test_db")

    def _load(service_name: str) -> Any:
        if service_name in cache:
            return cache[service_name]

        svc_dir = str(ROOT / "services" / service_name)
        os.environ["DB_MODE"] = "sqlite"
        os.environ["DATA_DIR"] = str(data_dir)
        os.environ["ENABLE_AUDIT_PUBLISH"] = "false"
        os.environ["STRICT_CROSS_SERVICE_VALIDATION"] = "false"
        os.environ["AUDIT_LOG_PATH"] = str(data_dir / "audit_events.jsonl")
        os.environ.pop("DATABASE_URL", None)

        # Wyczysc poprzedni alias pakietu 'app' z sys.modules, aby uniknac kolizji nazw
        to_remove = [k for k in sys.modules if k == "app" or k.startswith("app.")]
        for k in to_remove:
            del sys.modules[k]

        if svc_dir in sys.path:
            sys.path.remove(svc_dir)
        sys.path.insert(0, svc_dir)

        module = importlib.import_module("app.main")
        cache[service_name] = module
        return module

    return _load
