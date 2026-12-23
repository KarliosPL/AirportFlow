from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

RESOURCE_STATUS = Literal["DOSTEPNY", "ZAREZERWOWANY", "W_UZYCIU", "SERWIS", "AWARIA", "WYLACZONY"]


class ResourceCreate(BaseModel):
    id_lotniska: int = 1
    typ_zasobu: str = Field(..., min_length=2, max_length=40)
    nr_inwentarzowy: str = Field(..., min_length=2, max_length=30)
    status: RESOURCE_STATUS = "DOSTEPNY"
    ostatni_przeglad: Optional[date] = None


class ResourceStatusUpdate(BaseModel):
    status: RESOURCE_STATUS
    ostatni_przeglad: Optional[date] = None


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zasobu: int
    id_lotniska: int
    typ_zasobu: str
    nr_inwentarzowy: str
    status: str
    ostatni_przeglad: Optional[date] = None


class ReservationCreate(BaseModel):
    id_zasobu: int
    id_zadania: int
    czas_od: datetime
    czas_do: datetime
    status: Literal["POTWIERDZONA", "OCZEKUJACA", "ZAKONCZONA", "ANULOWANA"] = "POTWIERDZONA"


class ReservationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_rezerwacji: int
    id_zasobu: int
    id_zadania: int
    czas_od: datetime
    czas_do: datetime
    status: str
