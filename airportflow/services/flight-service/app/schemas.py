from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

FLIGHT_STATUS = Literal[
    "ZAPLANOWANY",
    "ODPRAWA",
    "BOARDING",
    "OPOZNIONY",
    "W_LOCIE",
    "WYLADOWAL",
    "ZAKONCZONY",
    "ODWOLANY",
]


class AirlineCreate(BaseModel):
    kod_iata: str = Field(..., min_length=2, max_length=3)
    nazwa: str = Field(..., min_length=2, max_length=120)
    kraj: str = Field(..., min_length=2, max_length=80)


class AirlineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_linii: int
    kod_iata: str
    nazwa: str
    kraj: str


class AircraftCreate(BaseModel):
    id_linii: int
    nr_rejestracyjny: str = Field(..., min_length=3, max_length=20)
    model: str = Field(..., min_length=2, max_length=80)
    kategoria_icao: Literal["A", "B", "C", "D", "E", "F"] = "C"
    liczba_miejsc: int = Field(..., ge=1, le=900)
    status: str = "AKTYWNY"


class AircraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_samolotu: int
    id_linii: int
    nr_rejestracyjny: str
    model: str
    kategoria_icao: str
    liczba_miejsc: int
    status: str


class FlightCreate(BaseModel):
    numer_lotu: str = Field(..., min_length=3, max_length=20)
    id_linii: int
    id_samolotu: int
    id_lotniska_wylotu: int = 1
    id_lotniska_przylotu: int = 2
    typ_operacji: Literal["PRZYLOT", "ODLOT"] = "ODLOT"
    planowany_wylot: datetime
    planowany_przylot: datetime
    status: FLIGHT_STATUS = "ZAPLANOWANY"
    kod_opoznienia: Optional[str] = None
    minuty_opoznienia: int = Field(default=0, ge=0)
    liczba_pasazerow: int = Field(default=120, ge=0)


class FlightUpdate(BaseModel):
    planowany_wylot: Optional[datetime] = None
    planowany_przylot: Optional[datetime] = None
    rzeczywisty_wylot: Optional[datetime] = None
    rzeczywisty_przylot: Optional[datetime] = None
    status: Optional[FLIGHT_STATUS] = None
    kod_opoznienia: Optional[str] = None
    minuty_opoznienia: Optional[int] = Field(default=None, ge=0)
    liczba_pasazerow: Optional[int] = Field(default=None, ge=0)
    powod: Optional[str] = None


class FlightStatusUpdate(BaseModel):
    status: FLIGHT_STATUS
    kod_opoznienia: Optional[str] = None
    minuty_opoznienia: Optional[int] = Field(default=None, ge=0)
    rzeczywisty_wylot: Optional[datetime] = None
    rzeczywisty_przylot: Optional[datetime] = None
    powod: Optional[str] = "Aktualizacja statusu operacyjnego"


class FlightEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zdarzenia: int
    id_lotu: int
    id_uzytkownika: Optional[int] = None
    typ_zdarzenia: str
    wartosc_stara: Optional[str] = None
    wartosc_nowa: Optional[str] = None
    powod: Optional[str] = None
    utworzono_at: datetime


class FlightOut(BaseModel):
    id_lotu: int
    numer_lotu: str
    id_linii: int
    linia_nazwa: str
    linia_kod: str
    id_samolotu: int
    samolot_reg: str
    samolot_model: str
    samolot_kategoria_icao: str
    liczba_miejsc: int
    id_lotniska_wylotu: int
    id_lotniska_przylotu: int
    typ_operacji: str
    planowany_wylot: datetime
    planowany_przylot: datetime
    rzeczywisty_wylot: Optional[datetime] = None
    rzeczywisty_przylot: Optional[datetime] = None
    status: str
    kod_opoznienia: Optional[str] = None
    minuty_opoznienia: int
    liczba_pasazerow: int
