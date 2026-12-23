from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .store import AuditLogStore


def seed_audit(store: AuditLogStore) -> None:
    if store.count() > 0:
        return
    base = datetime.now(timezone.utc)
    store.append(
        typ_zdarzenia="SystemBootstrapped",
        zrodlo_serwisu="reporting-audit-service",
        typ_encji="System",
        id_encji="cluster",
        poziom="INFO",
        podsumowanie="Uruchomiono klaster mikroserwisow AirportFlow w trybie demonstracyjnym.",
        szczegoly={"wersja": "1.0.0"},
        utworzono_at=base - timedelta(minutes=30),
    )
    store.append(
        typ_zdarzenia="FlightStatusChanged",
        zrodlo_serwisu="flight-service",
        typ_encji="Lot",
        id_encji="4",
        id_aktora=3,
        email_aktora="operator@airportflow.pl",
        rola_aktora="OPERATOR",
        poziom="WARNING",
        podsumowanie="Lot W61305 oznaczony jako OPOZNIONY (kod TECH).",
        szczegoly={"numer_lotu": "W61305", "kod_opoznienia": "TECH"},
        utworzono_at=base - timedelta(minutes=18),
    )
    store.append(
        typ_zdarzenia="AllocationCreated",
        zrodlo_serwisu="allocation-service",
        typ_encji="PrzydzialInfrastruktury",
        id_encji="1",
        id_aktora=3,
        email_aktora="operator@airportflow.pl",
        rola_aktora="OPERATOR",
        poziom="INFO",
        podsumowanie="Przydzielono pas 11/29, stanowisko S2 i bramke A2 do lotu LO381.",
        szczegoly={"id_lotu": 1},
        utworzono_at=base - timedelta(minutes=12),
    )
    store.append(
        typ_zdarzenia="ResourceStatusChanged",
        zrodlo_serwisu="resource-service",
        typ_encji="ZasobNaziemny",
        id_encji="5",
        id_aktora=4,
        email_aktora="planner@airportflow.pl",
        rola_aktora="PLANNER",
        poziom="WARNING",
        podsumowanie="Odladzarka GSE-DI-005 skierowana na SERWIS.",
        szczegoly={"nr_inwentarzowy": "GSE-DI-005"},
        utworzono_at=base - timedelta(minutes=7),
    )
