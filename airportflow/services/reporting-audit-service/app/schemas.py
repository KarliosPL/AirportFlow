from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zdarzenia: int
    typ_zdarzenia: str
    zrodlo_serwisu: str
    typ_encji: str
    id_encji: Optional[str] = None
    id_aktora: Optional[int] = None
    email_aktora: Optional[str] = None
    rola_aktora: Optional[str] = None
    poziom: str
    podsumowanie: str
    szczegoly_json: Optional[str] = None
    utworzono_at: datetime


class AirlineOperationsItem(BaseModel):
    linia_kod: str
    linia_nazwa: str
    liczba_lotow: int
    udzial_procent: float
    srednie_opoznienie_min: float
    punktualnosc_otp_proc: float


class DashboardSummary(BaseModel):
    wygenerowano_at: datetime
    czas_agregacji_ms: float
    loty_lacznie: int
    loty_aktywne: int
    loty_opoznione: int
    punktualnosc_otp_proc: float
    loty_wg_statusu: Dict[str, int]
    zadania_lacznie: int
    zadania_wg_statusu: Dict[str, int]
    zadania_wg_priorytetu: Dict[str, int]
    przydzialy_aktywne: int
    pasy_aktywne: int
    pasy_lacznie: int
    bramki_dostepne: int
    bramki_lacznie: int
    stanowiska_wolne: int
    stanowiska_lacznie: int
    zmiany_aktywne: int
    przypisania_lacznie: int
    zasoby_dostepne: int
    zasoby_lacznie: int
    rezerwacje_aktywne: int
    zdarzenia_audytowe_lacznie: int
    ostrzezenia_i_bledy: int
    statystyki_linii: List[AirlineOperationsItem]
    uslugi_status: Dict[str, str]
