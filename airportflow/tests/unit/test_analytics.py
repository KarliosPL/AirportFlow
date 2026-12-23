from __future__ import annotations

import importlib.util
from pathlib import Path

ANALYTICS_PATH = (
    Path(__file__).resolve().parent.parent.parent
    / "services"
    / "reporting-audit-service"
    / "app"
    / "analytics.py"
)
spec = importlib.util.spec_from_file_location("analytics_mod", ANALYTICS_PATH)
analytics = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(analytics)


def test_no_passenger_forecast_function():
    assert not hasattr(analytics, "forecast_passenger_traffic")
    assert hasattr(analytics, "compute_airline_operations")


def test_compute_airline_operations_ranking():
    sample_flights = [
        {
            "linia_kod": "LO",
            "linia_nazwa": "PLL LOT",
            "minuty_opoznienia": 0,
            "status": "ZAKONCZONY",
        },
        {
            "linia_kod": "LO",
            "linia_nazwa": "PLL LOT",
            "minuty_opoznienia": 10,
            "status": "BOARDING",
        },
        {
            "linia_kod": "FR",
            "linia_nazwa": "Ryanair",
            "minuty_opoznienia": 40,
            "status": "OPOZNIONY",
        },
    ]
    res = analytics.compute_airline_operations(sample_flights)
    assert len(res) == 2

    lo = res[0]
    assert lo["linia_kod"] == "LO"
    assert lo["linia_nazwa"] == "PLL LOT"
    assert lo["liczba_lotow"] == 2
    assert lo["punktualnosc_otp_proc"] == 100.0
    assert lo["srednie_opoznienie_min"] == 5.0
    assert lo["udzial_procent"] == round(2 / 3 * 100.0, 1)

    fr = res[1]
    assert fr["linia_kod"] == "FR"
    assert fr["liczba_lotow"] == 1
    assert fr["punktualnosc_otp_proc"] == 0.0
    assert fr["srednie_opoznienie_min"] == 40.0

    for row in res:
        for key in row:
            assert "pasazer" not in key.lower()


def test_compute_airline_operations_empty():
    assert analytics.compute_airline_operations([]) == []
