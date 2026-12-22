"""Algorytmy wykrywania konfliktow czasowych dla przydzialow, zmian i rezerwacji (FR-10, FR-17, R-03)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, Optional, Tuple


def normalize_dt(dt: datetime) -> datetime:
    """Normalizuje datetime do naive UTC dla spojnego porownywania w Oracle i SQLite."""
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def intervals_overlap(
    start_a: datetime,
    end_a: datetime,
    start_b: datetime,
    end_b: datetime,
) -> bool:
    """
    Zwraca True, gdy przedzialy [start_a, end_a) oraz [start_b, end_b) nakladaja sie.
    Sasiednie przedzialy (end_a == start_b) NIE sa traktowane jako konflikt.
    """
    a0, a1 = normalize_dt(start_a), normalize_dt(end_a)
    b0, b1 = normalize_dt(start_b), normalize_dt(end_b)
    return a0 < b1 and b0 < a1


def validate_time_range(start: datetime, end: datetime, field_label: str = "Przedzial czasu") -> None:
    """Sprawdza czy czas zakonczenia jest pozniejszy niz czas rozpoczecia."""
    if normalize_dt(end) <= normalize_dt(start):
        raise ValueError(f"{field_label}: czas zakonczenia musi byc pozniejszy niz rozpoczecia.")


def find_first_overlap(
    candidate_start: datetime,
    candidate_end: datetime,
    existing: Iterable[Tuple[int, datetime, datetime, str]],
    exclude_id: Optional[int] = None,
) -> Optional[Tuple[int, datetime, datetime, str]]:
    """Zwraca pierwszy kolidujacy rekord z kolekcji (id, start, end, label)."""
    for rec_id, s, e, label in existing:
        if exclude_id is not None and rec_id == exclude_id:
            continue
        if intervals_overlap(candidate_start, candidate_end, s, e):
            return (rec_id, s, e, label)
    return None
