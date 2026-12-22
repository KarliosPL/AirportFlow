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


def test_compute_airline_activity_ranking():
    sample_flights = [
        {"linia_kod": "LO", "linia_nazwa": "PLL LOT", "liczba_pasazerow": 180, "minuty_opoznienia": 0, "status": "ZAKONCZONY"},
        {"linia_kod": "LO", "linia_nazwa": "PLL LOT", "liczba_pasazerow": 220, "minuty_opoznienia": 10, "status": "BOARDING"},
        {"linia_kod": "FR", "linia_nazwa": "Ryanair", "liczba_pasazerow": 160, "minuty_opoznienia": 40, "status": "OPOZNIONY"},
    ]
    res = analytics.compute_airline_activity(sample_flights)
    assert len(res) == 2
    assert res[0]["linia_kod"] == "LO"
    assert res[0]["punktualnosc_otp_proc"] == 100.0
    assert res[1]["linia_kod"] == "FR"
    assert res[1]["punktualnosc_otp_proc"] == 0.0


def test_forecast_passenger_traffic_windows():
    sample_flights = [
        {
            "typ_operacji": "ODLOT",
            "status": "ZAPLANOWANY",
            "planowany_wylot": "2026-12-10T10:15:00",
            "liczba_pasazerow": 200,
            "liczba_miejsc": 220,
        },
        {
            "typ_operacji": "ODLOT",
            "status": "ZAPLANOWANY",
            "planowany_wylot": "2026-12-10T10:45:00",
            "liczba_pasazerow": 180,
            "liczba_miejsc": 190,
        },
    ]
    res = analytics.forecast_passenger_traffic(sample_flights)
    assert len(res) == 1
    assert res[0]["godzina"] == "10:00"
    assert res[0]["prognozowani_pasazerowie"] == 380
    assert res[0]["poziom_obciazenia"] == "WYSOKIE"
    assert res[0]["rekomendowane_bramki"] >= 2
