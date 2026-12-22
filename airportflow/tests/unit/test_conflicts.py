from __future__ import annotations

from datetime import datetime, timezone

import pytest

from airportflow_common.conflicts import (
    find_first_overlap,
    intervals_overlap,
    validate_time_range,
)


def test_overlapping_intervals_detected():
    t0 = datetime(2026, 12, 10, 10, 0)
    t1 = datetime(2026, 12, 10, 12, 0)
    t2 = datetime(2026, 12, 10, 11, 0)
    t3 = datetime(2026, 12, 10, 13, 0)
    assert intervals_overlap(t0, t1, t2, t3) is True


def test_adjacent_intervals_are_not_conflict():
    t0 = datetime(2026, 12, 10, 10, 0)
    t1 = datetime(2026, 12, 10, 12, 0)
    t2 = datetime(2026, 12, 10, 12, 0)
    t3 = datetime(2026, 12, 10, 14, 0)
    assert intervals_overlap(t0, t1, t2, t3) is False


def test_timezone_aware_and_naive_comparison():
    aware_start = datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc)
    aware_end = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
    naive_start = datetime(2026, 12, 10, 11, 30)
    naive_end = datetime(2026, 12, 10, 13, 0)
    assert intervals_overlap(aware_start, aware_end, naive_start, naive_end) is True


def test_validate_time_range_rejects_inverted():
    with pytest.raises(ValueError):
        validate_time_range(
            datetime(2026, 12, 10, 14, 0),
            datetime(2026, 12, 10, 12, 0),
            "Przydzial",
        )


def test_find_first_overlap_honors_exclude_id():
    existing = [
        (1, datetime(2026, 12, 10, 10, 0), datetime(2026, 12, 10, 12, 0), "Lot #1"),
        (2, datetime(2026, 12, 10, 14, 0), datetime(2026, 12, 10, 15, 0), "Lot #2"),
    ]
    assert find_first_overlap(
        datetime(2026, 12, 10, 10, 30),
        datetime(2026, 12, 10, 11, 30),
        existing,
        exclude_id=1,
    ) is None
    hit = find_first_overlap(
        datetime(2026, 12, 10, 11, 0),
        datetime(2026, 12, 10, 13, 0),
        existing,
    )
    assert hit is not None and hit[0] == 1
