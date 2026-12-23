from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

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
    nazwa: str = Field(..., min_length=2, max_length=100)
    kraj: str = Field(..., min_length=2, max_length=60)


class AirlineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_linii: int
    kod_iata: str
    nazwa: str
    kraj: str


class AircraftCreate(BaseModel):
    id_linii: int
    nr_rejestracyjny: str = Field(..., min_length=3, max_length=15)
    model: str = Field(..., min_length=2, max_length=50)
    kategoria_icao: Literal["A", "B", "C", "D", "E", "F"] = "C"
    liczba_miejsc: int = Field(..., ge=1, le=900)
    status: str = Field(default="AKTYWNY", max_length=20)


class AircraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_samolotu: int
    id_linii: int
    nr_rejestracyjny: str
    model: str
    kategoria_icao: str
    liczba_miejsc: int
    status: str

    @field_validator("kategoria_icao", mode="before")
    @classmethod
    def _strip_char(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class FlightCreate(BaseModel):
    numer_lotu: str = Field(..., min_length=3, max_length=10)
    id_linii: int
    id_samolotu: int
    id_lotniska_wylotu: int = 1
    id_lotniska_przylotu: int = 2
    planowany_wylot: datetime
    rzeczywisty_wylot: Optional[datetime] = None
    planowany_przylot: datetime
    rzeczywisty_przylot: Optional[datetime] = None
    status: FLIGHT_STATUS = "ZAPLANOWANY"
    kod_opoznienia: Optional[str] = Field(default=None, max_length=10)


class FlightUpdate(BaseModel):
    numer_lotu: Optional[str] = Field(default=None, min_length=3, max_length=10)
    id_linii: Optional[int] = None
    id_samolotu: Optional[int] = None
    id_lotniska_wylotu: Optional[int] = None
    id_lotniska_przylotu: Optional[int] = None
    planowany_wylot: Optional[datetime] = None
    planowany_przylot: Optional[datetime] = None
    rzeczywisty_wylot: Optional[datetime] = None
    rzeczywisty_przylot: Optional[datetime] = None
    status: Optional[FLIGHT_STATUS] = None
    kod_opoznienia: Optional[str] = Field(default=None, max_length=10)
    powod: Optional[str] = None


class FlightStatusUpdate(BaseModel):
    status: FLIGHT_STATUS
    kod_opoznienia: Optional[str] = Field(default=None, max_length=10)
    rzeczywisty_wylot: Optional[datetime] = None
    rzeczywisty_przylot: Optional[datetime] = None
    powod: Optional[str] = "Aktualizacja statusu operacyjnego"


class FlightEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zdarzenia: int
    id_lotu: int
    id_uzytkownika: Optional[int] = None
    typ_zdarzenia: str
    stara_wartosc: Optional[str] = None
    nowa_wartosc: Optional[str] = None
    powod: Optional[str] = None
    czas_zdarzenia: datetime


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
    kierunek_operacji: str
    planowany_wylot: datetime
    rzeczywisty_wylot: Optional[datetime] = None
    planowany_przylot: datetime
    rzeczywisty_przylot: Optional[datetime] = None
    status: str
    kod_opoznienia: Optional[str] = None
    minuty_opoznienia: int
