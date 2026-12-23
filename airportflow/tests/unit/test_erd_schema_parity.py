"""Testy scislej zgodnosci 1:1 miedzy ANSI/Postgres DDL, Oracle 23c DDL oraz modelami ORM."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Set

from airportflow_common.database import Base

ROOT = Path(__file__).resolve().parent.parent.parent

REFERENCE_DDL = ROOT / "db" / "reference" / "erd_1to1_ansi_postgres.sql"
ORACLE_DDL = ROOT / "db" / "oracle" / "02_ddl_tables.sql"

DOMAIN_SERVICES = [
    "identity-service",
    "infrastructure-service",
    "flight-service",
    "allocation-service",
    "task-service",
    "personnel-service",
    "resource-service",
]

EXPECTED_TABLES: Set[str] = {
    "linie_lotnicze",
    "samoloty",
    "loty",
    "historia_zdarzen_lotu",
    "lotniska",
    "pasy_startowe",
    "stanowiska_postojowe",
    "bramki",
    "przydzialy_infrastruktury",
    "role",
    "uzytkownicy",
    "zmiany",
    "zadania_operacyjne",
    "przydzial_zadan_personel",
    "zasoby_naziemne",
    "rezerwacje_zasobow",
}

TABLE_CONSTRAINT_KEYWORDS = {
    "constraint",
    "primary",
    "foreign",
    "unique",
    "check",
}


def _strip_sql_comments(sql: str) -> str:
    """Usuwa komentarze blokowe /* ... */ oraz liniowe -- ... z kodu SQL."""
    sql = re.sub(r"/\*.*?\*/", "", sql, flags=re.DOTALL)
    sql = re.sub(r"--[^\n]*", "", sql)
    return sql


def _split_top_level_commas(body: str) -> list[str]:
    """Dzieli tresc CREATE TABLE po przecinkach na poziomie nawiasow 0."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    for ch in body:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf))
    return parts


def _parse_sql_tables(sql_path: Path) -> Dict[str, Set[str]]:
    """Parsuje definicje CREATE TABLE i zwraca mape {nazwa_tabeli: {kolumny}}."""
    raw = sql_path.read_text(encoding="utf-8")
    sql = _strip_sql_comments(raw)
    tables: Dict[str, Set[str]] = {}

    pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?"
        r"([\"`\w.]+)\s*\(",
        flags=re.IGNORECASE,
    )

    pos = 0
    while True:
        match = pattern.search(sql, pos)
        if not match:
            break

        full_name = match.group(1)
        table_name = full_name.split(".")[-1].strip('"`').lower()

        start_idx = match.end()
        depth = 1
        idx = start_idx
        while idx < len(sql) and depth > 0:
            if sql[idx] == "(":
                depth += 1
            elif sql[idx] == ")":
                depth -= 1
            idx += 1

        body = sql[start_idx : idx - 1]
        cols: Set[str] = set()
        for item in _split_top_level_commas(body):
            stripped = item.strip()
            if not stripped:
                continue
            first_token = stripped.split()[0].strip('"`').lower()
            if first_token in TABLE_CONSTRAINT_KEYWORDS:
                continue
            cols.add(first_token)

        assert table_name not in tables, f"Zduplikowana tabela {table_name} w {sql_path}"
        tables[table_name] = cols
        pos = idx

    return tables


def _collect_orm_tables(service_loader) -> Dict[str, Set[str]]:
    """Laduje mikroserwisy domenowe przez service_loader i zbiera tabele z Base.metadata."""
    for service_name in DOMAIN_SERVICES:
        service_loader(service_name)

    return {
        tbl_name.lower(): {c.name.lower() for c in tbl.columns}
        for tbl_name, tbl in Base.metadata.tables.items()
    }


def test_reporting_audit_has_no_sql_models_file():
    models_path = ROOT / "services" / "reporting-audit-service" / "app" / "models.py"
    assert not models_path.exists(), (
        "reporting-audit-service nie powinien posiadac pliku app/models.py (audyt w JSONL)"
    )


def test_erd_exact_1to1_schema_parity(service_loader):
    assert REFERENCE_DDL.exists(), f"Brak pliku {REFERENCE_DDL}"
    assert ORACLE_DDL.exists(), f"Brak pliku {ORACLE_DDL}"

    ref_tables = _parse_sql_tables(REFERENCE_DDL)
    oracle_tables = _parse_sql_tables(ORACLE_DDL)
    orm_tables = _collect_orm_tables(service_loader)

    assert "zdarzenia_audytowe" not in ref_tables
    assert "zdarzenia_audytowe" not in oracle_tables
    assert "zdarzenia_audytowe" not in orm_tables

    assert len(ref_tables) == 16, f"Oczekiwano 16 tabel w reference DDL, jest {len(ref_tables)}"
    assert len(oracle_tables) == 16, f"Oczekiwano 16 tabel w Oracle DDL, jest {len(oracle_tables)}"
    assert len(orm_tables) == 16, f"Oczekiwano 16 tabel w ORM, jest {len(orm_tables)}"

    assert set(ref_tables.keys()) == EXPECTED_TABLES
    assert set(oracle_tables.keys()) == EXPECTED_TABLES
    assert set(orm_tables.keys()) == EXPECTED_TABLES

    for tbl in sorted(EXPECTED_TABLES):
        assert ref_tables[tbl] == oracle_tables[tbl], (
            f"Rozbieznosc kolumn reference vs Oracle dla tabeli '{tbl}': "
            f"only_ref={ref_tables[tbl] - oracle_tables[tbl]}, "
            f"only_oracle={oracle_tables[tbl] - ref_tables[tbl]}"
        )
        assert ref_tables[tbl] == orm_tables[tbl], (
            f"Rozbieznosc kolumn reference vs ORM dla tabeli '{tbl}': "
            f"only_ref={ref_tables[tbl] - orm_tables[tbl]}, "
            f"only_orm={orm_tables[tbl] - ref_tables[tbl]}"
        )
