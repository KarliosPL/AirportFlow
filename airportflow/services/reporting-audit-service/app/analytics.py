"""Analityka operacyjna lotniska: statystyki punktualnosci i aktywnosci linii lotniczych."""

from __future__ import annotations

from typing import Any, Dict, List


def compute_airline_operations(flights: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Oblicza podstawowe statystyki operacyjne przewoznikow na podstawie liczby lotow i OTP."""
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
                "delay_sum": 0,
                "on_time": 0,
            }
        g = grouped[code]
        g["flights"] += 1
        delay = int(f.get("minuty_opoznienia") or 0)
        g["delay_sum"] += delay
        if delay <= 15 and f.get("status") != "ODWOLANY":
            g["on_time"] += 1

    results: List[Dict[str, Any]] = []
    for g in grouped.values():
        cnt = g["flights"]
        share = round((cnt / total_flights) * 100.0, 1)
        avg_delay = round(g["delay_sum"] / cnt, 1)
        otp = round((g["on_time"] / cnt) * 100.0, 1)
        results.append(
            {
                "linia_kod": g["linia_kod"],
                "linia_nazwa": g["linia_nazwa"],
                "liczba_lotow": cnt,
                "udzial_procent": share,
                "srednie_opoznienie_min": avg_delay,
                "punktualnosc_otp_proc": otp,
            }
        )

    results.sort(key=lambda x: (-x["liczba_lotow"], x["linia_kod"]))
    return results
