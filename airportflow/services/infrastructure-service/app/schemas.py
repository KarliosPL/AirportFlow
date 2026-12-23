from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AirportCreate(BaseModel):
    kod_iata: str = Field(..., min_length=3, max_length=3)
    kod_icao: str = Field(..., min_length=4, max_length=4)
    nazwa: str = Field(..., min_length=2, max_length=120)
    miasto: str = Field(..., min_length=2, max_length=80)
    kraj: str = Field(..., min_length=2, max_length=60)
    strefa_czasowa: str = Field(default="Europe/Warsaw", min_length=2, max_length=40)
    status: Literal["AKTYWNE", "KONSERWACJA", "TYMCZASOWO_ZAMKNIETE", "WYLACZONE"] = "AKTYWNE"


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

    @field_validator("kod_iata", "kod_icao", mode="before")
    @classmethod
    def _strip_char(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class RunwayCreate(BaseModel):
    id_lotniska: int = 1
    oznaczenie: str = Field(..., min_length=2, max_length=10)
    dlugosc_m: int = Field(..., ge=500, le=6000)
    status: Literal["AKTYWNY", "ZAJETY", "KONSERWACJA", "WYLACZONY"] = "AKTYWNY"


class RunwayOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_pasa: int
    id_lotniska: int
    oznaczenie: str
    dlugosc_m: int
    status: str


class StandCreate(BaseModel):
    id_lotniska: int = 1
    numer_stanowiska: str = Field(..., min_length=1, max_length=15)
    max_kategoria_icao: Literal["A", "B", "C", "D", "E", "F"] = "C"
    czy_rekaw: bool = True
    status: Literal["WOLNE", "ZAJETE", "KONSERWACJA", "WYLACZONE"] = "WOLNE"


class StandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_stanowiska: int
    id_lotniska: int
    numer_stanowiska: str
    max_kategoria_icao: str
    czy_rekaw: bool
    status: str

    @field_validator("max_kategoria_icao", mode="before")
    @classmethod
    def _strip_char(cls, value: str) -> str:
        return value.strip() if isinstance(value, str) else value


class GateCreate(BaseModel):
    id_lotniska: int = 1
    id_stanowiska: Optional[int] = None
    terminal: str = Field(..., min_length=1, max_length=20)
    numer_bramki: str = Field(..., min_length=1, max_length=10)
    status: Literal["AKTYWNA", "BOARDING", "KONSERWACJA", "WYLACZONA"] = "AKTYWNA"


class GateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_bramki: int
    id_lotniska: int
    id_stanowiska: Optional[int] = None
    terminal: str
    numer_bramki: str
    status: str


class InfraStatusUpdate(BaseModel):
    status: str
