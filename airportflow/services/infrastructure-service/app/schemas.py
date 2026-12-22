from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AirportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_lotniska: int
    kod_iata: str
    kod_icao: str
    nazwa: str
    miasto: str
    kraj: str
    strefa_czasowa: str
    status: str


class RunwayCreate(BaseModel):
    id_lotniska: int = 1
    oznaczenie: str = Field(..., min_length=2, max_length=20)
    dlugosc_m: int = Field(..., ge=500, le=6000)
    szerokosc_m: int = Field(default=45, ge=15, le=100)
    status: Literal["AKTYWNY", "ZAJETY", "KONSERWACJA", "WYLACZONY"] = "AKTYWNY"


class RunwayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_pasa: int
    id_lotniska: int
    oznaczenie: str
    dlugosc_m: int
    szerokosc_m: int
    status: str


class StandCreate(BaseModel):
    id_lotniska: int = 1
    numer: str = Field(..., min_length=1, max_length=20)
    max_kategoria_icao: Literal["A", "B", "C", "D", "E", "F"] = "C"
    czy_rekaw: bool = True
    status: Literal["WOLNE", "ZAJETE", "KONSERWACJA", "WYLACZONE"] = "WOLNE"


class StandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_stanowiska: int
    id_lotniska: int
    numer: str
    max_kategoria_icao: str
    czy_rekaw: bool
    status: str


class GateCreate(BaseModel):
    id_lotniska: int = 1
    id_stanowiska: Optional[int] = None
    terminal: str = Field(..., min_length=1, max_length=20)
    numer: str = Field(..., min_length=1, max_length=20)
    status: Literal["AKTYWNA", "BOARDING", "KONSERWACJA", "WYLACZONA"] = "AKTYWNA"


class GateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_bramki: int
    id_lotniska: int
    id_stanowiska: Optional[int] = None
    terminal: str
    numer: str
    status: str


class InfraStatusUpdate(BaseModel):
    status: str
