from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class AllocationCreate(BaseModel):
    id_lotu: int
    id_lotniska: int = 1
    typ_operacji: Literal["PRZYLOT", "ODLOT"] = "ODLOT"
    id_pasa: Optional[int] = None
    id_stanowiska: Optional[int] = None
    id_bramki: Optional[int] = None
    czas_od: datetime
    czas_do: datetime
    status: Literal["AKTYWNY", "PLANOWANY", "ZAKONCZONY", "ANULOWANY"] = "AKTYWNY"
    uwagi: Optional[str] = Field(default=None, max_length=500)


class AllocationUpdate(BaseModel):
    id_pasa: Optional[int] = None
    id_stanowiska: Optional[int] = None
    id_bramki: Optional[int] = None
    czas_od: Optional[datetime] = None
    czas_do: Optional[datetime] = None
    status: Optional[Literal["AKTYWNY", "PLANOWANY", "ZAKONCZONY", "ANULOWANY"]] = None
    uwagi: Optional[str] = None


class AllocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_przydzialu: int
    id_lotu: int
    id_lotniska: int
    typ_operacji: str
    id_pasa: Optional[int] = None
    id_stanowiska: Optional[int] = None
    id_bramki: Optional[int] = None
    czas_od: datetime
    czas_do: datetime
    status: str
    uwagi: Optional[str] = None
    utworzyl_id: Optional[int] = None
    utworzono_at: datetime
