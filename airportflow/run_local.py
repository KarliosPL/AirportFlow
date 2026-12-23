"""Lokalny orkiestrator AirportFlow uruchamiajacy wszystkie mikroserwisy bez Dockera (tryb SQLite)."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent
SHARED = ROOT / "shared"
DATA_DIR = ROOT / "data"

SERVICES: List[Tuple[str, int]] = [
    ("reporting-audit-service", 8008),
    ("identity-service", 8001),
    ("flight-service", 8002),
    ("infrastructure-service", 8003),
    ("allocation-service", 8004),
    ("task-service", 8005),
    ("personnel-service", 8006),
    ("resource-service", 8007),
    ("api-gateway", 8000),
    ("web-ui", 8080),
]


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    procs: List[Tuple[str, subprocess.Popen]] = []

    base_env = os.environ.copy()
    base_env["DB_MODE"] = "sqlite"
    base_env["DATA_DIR"] = str(DATA_DIR)
    base_env["AUDIT_LOG_PATH"] = str(DATA_DIR / "audit_events.jsonl")
    base_env["STRICT_CROSS_SERVICE_VALIDATION"] = "true"
    base_env["MAIN_AIRPORT_ID"] = "1"
    base_env["PUBLIC_API_GATEWAY_URL"] = "http://localhost:8000"

    print("Uruchamianie klastra lokalnego AirportFlow (10 uslug)...")
    try:
        for name, port in SERVICES:
            svc_dir = ROOT / "services" / name
            env = base_env.copy()
            env["PYTHONPATH"] = f"{SHARED}{os.pathsep}{svc_dir}"
            cmd = [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--log-level",
                "warning",
            ]
            proc = subprocess.Popen(cmd, cwd=str(svc_dir), env=env)
            procs.append((name, proc))
            print(f"  -> {name:<25} http://localhost:{port}")
            time.sleep(0.25)

        print("\nGotowe! Otworz panel Web UI: http://localhost:8080")
        print("Dokumentacja API Gateway:   http://localhost:8000/docs")
        print("Status klastra:             http://localhost:8000/api/v1/health/cluster")
        print("Nacisnij Ctrl+C aby zatrzymac wszystkie mikroserwisy.\n")

        while True:
            time.sleep(1.0)
            for name, p in procs:
                if p.poll() is not None:
                    print(f"[UWAGA] Usluga {name} zakonczyla prace z kodem {p.returncode}")
    except KeyboardInterrupt:
        print("\nZatrzymywanie wszystkich mikroserwisow...")
    finally:
        for _, p in procs:
            if p.poll() is None:
                try:
                    p.send_signal(signal.SIGTERM)
                except Exception:
                    p.terminate()
        for _, p in procs:
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()
        print("Klaster zatrzymany.")


if __name__ == "__main__":
    main()
