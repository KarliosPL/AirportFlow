from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

RESOURCE_STATUS = Literal["DOSTEPNY", "ZAREZERWOWANY", "W_UZYCIU", "SERWIS", "AWARIA", "WYLACZONY"]


class ResourceCreate(BaseModel):
    id_lotniska: int = 1
    nazwa: str = Field(..., min_length=2, max_length=120)
    typ: str = Field(..., min_length=2, max_length=50)
    nr_inwentarzowy: str = Field(..., min_length=2, max_length=40)
    status: RESOURCE_STATUS = "DOSTEPNY"
    data_przegladu: Optional[date] = None
    uwagi: Optional[str] = None


class ResourceStatusUpdate(BaseModel):
    status: RESOURCE_STATUS
    uwagi: Optional[str] = None


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zasobu: int
    id_lotniska: int
    nazwa: str
    typ: str
    nr_inwentarzowy: str
    status: str
    data_przegladu: Optional[date] = None
    uwagi: Optional[str] = None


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
    utworzyl_id: Optional[int] = None
    utworzono_at: datetime
