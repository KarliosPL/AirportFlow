"""Agregator logow JSON ze wszystkich 11 kontenerow Docker Compose AirportFlow."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

CONTAINERS: List[str] = [
    "airportflow-oracle-db",
    "airportflow-identity-service",
    "airportflow-flight-service",
    "airportflow-infrastructure-service",
    "airportflow-allocation-service",
    "airportflow-task-service",
    "airportflow-personnel-service",
    "airportflow-resource-service",
    "airportflow-reporting-audit-service",
    "airportflow-api-gateway",
    "airportflow-web-ui",
]


def _parse_line(raw: str) -> Optional[Dict[str, Any]]:
    line = raw.strip()
    if not line:
        return None
    if "|" in line:
        prefix, rest = line.split("|", 1)
        container = prefix.strip()
        payload_str = rest.strip()
    else:
        container = "unknown"
        payload_str = line

    try:
        obj = json.loads(payload_str)
        if isinstance(obj, dict):
            obj.setdefault("container", container)
            return obj
    except Exception:
        pass
    return {
        "container": container,
        "level": "INFO",
        "message": payload_str,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Zbiera i filtruje logi JSON z docker compose.")
    parser.add_argument("-o", "--output", default="backups/cluster_logs.jsonl", help="Plik wyjsciowy JSONL")
    parser.add_argument("-f", "--compose-file", default="docker-compose.yml", help="Plik docker-compose")
    parser.add_argument("--level", default="", help="Filtr poziomu logow (np. INFO, WARNING, ERROR)")
    parser.add_argument("--service", default="", help="Filtr nazwy serwisu/kontenera")
    parser.add_argument("--tail", type=int, default=500, help="Liczba ostatnich linii per kontener")
    args = parser.parse_args()

    cmd = [
        "docker",
        "compose",
        "-f",
        args.compose_file,
        "logs",
        "--no-color",
        f"--tail={args.tail}",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        print(f"Blad pobierania logow: {proc.stderr}", file=sys.stderr)
        return proc.returncode

    level_filter = args.level.upper().strip()
    service_filter = args.service.lower().strip()
    records: List[Dict[str, Any]] = []

    for raw in (proc.stdout + "\n" + proc.stderr).splitlines():
        rec = _parse_line(raw)
        if rec is None:
            continue
        if level_filter and str(rec.get("level", "")).upper() != level_filter:
            continue
        if service_filter:
            haystack = f"{rec.get('service', '')} {rec.get('container', '')}".lower()
            if service_filter not in haystack:
                continue
        records.append(rec)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"Zapisano {len(records)} wpisow logow -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
