"""Analityka lotniskowa: wspolczynniki aktywnosci linii lotniczych i prognoza naplywu pasazerow."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, List


def compute_airline_activity(flights: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Oblicza indeks aktywnosci przewoznikow na podstawie liczby lotow, pasazerow i OTP."""
    if not flights:
        return []

    total_flights = len(flights)
    grouped: Dict[str, Dict[str, Any]] = {}
    for f in flights:
        code = str(f.get("linia_kod") or "UNK")
        name = str(f.get("linia_nazwa") or code)
        if code not in grouped:
            grouped[code] = {
                "linia_kod": code,
                "linia_nazwa": name,
                "flights": 0,
                "pax": 0,
                "delay_sum": 0,
                "on_time": 0,
            }
        g = grouped[code]
        g["flights"] += 1
        g["pax"] += int(f.get("liczba_pasazerow") or 0)
        delay = int(f.get("minuty_opoznienia") or 0)
        g["delay_sum"] += delay
        if delay <= 15 and f.get("status") != "ODWOLANY":
            g["on_time"] += 1

    max_pax = max((g["pax"] for g in grouped.values()), default=1) or 1
    results: List[Dict[str, Any]] = []
    for g in grouped.values():
        cnt = g["flights"]
        share = round((cnt / total_flights) * 100.0, 1)
        avg_delay = round(g["delay_sum"] / cnt, 1)
        otp = round((g["on_time"] / cnt) * 100.0, 1)
        # Wskaznik zlozony 0-100: 45% udzial operacji + 35% udzial pasazerow + 20% punktualnosc OTP
        pax_norm = (g["pax"] / max_pax) * 100.0
        index_score = round(0.45 * share + 0.35 * pax_norm + 0.20 * otp, 1)
        results.append(
            {
                "linia_kod": g["linia_kod"],
                "linia_nazwa": g["linia_nazwa"],
                "liczba_lotow": cnt,
                "udzial_procent": share,
                "liczba_pasazerow": g["pax"],
                "srednie_opoznienie_min": avg_delay,
                "punktualnosc_otp_proc": otp,
                "wspolczynnik_aktywnosci": index_score,
            }
        )

    results.sort(key=lambda x: x["wspolczynnik_aktywnosci"], reverse=True)
    return results


def forecast_passenger_traffic(
    flights: List[Dict[str, Any]],
    default_load_factor: float = 0.86,
) -> List[Dict[str, Any]]:
    """
    Prognozuje naplyw pasazerow w oknach godzinowych oraz rekomendowana liczbe bramek i personelu.
    Uwzglednia realna liczbe pasazerow lub szacunek na podstawie pojemnosci samolotu * load factor.
    """
    buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"ops": 0, "pax": 0})
    for f in flights:
        if f.get("status") == "ODWOLANY":
            continue
        raw_dt = f.get("planowany_wylot") if f.get("typ_operacji") == "ODLOT" else f.get("planowany_przylot")
        if not raw_dt:
            continue
        try:
            dt = datetime.fromisoformat(str(raw_dt).replace("Z", "+00:00"))
            hour_key = dt.strftime("%H:00")
        except ValueError:
            continue

        pax = int(f.get("liczba_pasazerow") or 0)
        seats = int(f.get("liczba_miejsc") or 160)
        est_pax = pax if pax > 0 else int(round(seats * default_load_factor))
        buckets[hour_key]["ops"] += 1
        buckets[hour_key]["pax"] += est_pax

    forecast: List[Dict[str, Any]] = []
    for hour in sorted(buckets.keys()):
        ops = buckets[hour]["ops"]
        pax = buckets[hour]["pax"]
        rec_gates = max(1, math.ceil(ops * 1.1))
        rec_staff = max(4, math.ceil(pax / 55.0) + ops * 2)
        if pax >= 350 or ops >= 3:
            load_level = "WYSOKIE"
        elif pax >= 180 or ops >= 2:
            load_level = "SREDNIE"
        else:
            load_level = "NISKIE"
        forecast.append(
            {
                "godzina": hour,
                "liczba_operacji": ops,
                "prognozowani_pasazerowie": pax,
                "rekomendowane_bramki": rec_gates,
                "rekomendowany_personel": rec_staff,
                "poziom_obciazenia": load_level,
            }
        )
    return forecast
