from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ShiftCreate(BaseModel):
    id_lotniska: int = 1
    id_uzytkownika: int
    czas_rozpoczecia: datetime
    czas_zakonczenia: datetime
    status: Literal["ZAPLANOWANA", "AKTYWNA", "ZAKONCZONA", "ANULOWANA"] = "ZAPLANOWANA"


class ShiftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zmiany: int
    id_lotniska: int
    id_uzytkownika: int
    czas_rozpoczecia: datetime
    czas_zakonczenia: datetime
    status: str


class AssignmentCreate(BaseModel):
    id_zadania: int
    id_uzytkownika: int
    rola_w_zadaniu: str = Field(default="Wykonawca", min_length=2, max_length=40)


class AssignmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zadania: int
    id_uzytkownika: int
    rola_w_zadaniu: str
    czas_przydzialu: datetime
