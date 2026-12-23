from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict


class AllocationCreate(BaseModel):
    id_lotu: int
    typ_operacji: Literal["PRZYLOT", "ODLOT"] = "ODLOT"
    id_pasa: Optional[int] = None
    id_stanowiska: Optional[int] = None
    id_bramki: Optional[int] = None
    czas_od: datetime
    czas_do: datetime
    status: Literal["AKTYWNY", "PLANOWANY", "ZAPLANOWANY", "ZAKONCZONY", "ANULOWANY"] = "AKTYWNY"


class AllocationUpdate(BaseModel):
    typ_operacji: Optional[Literal["PRZYLOT", "ODLOT"]] = None
    id_pasa: Optional[int] = None
    id_stanowiska: Optional[int] = None
    id_bramki: Optional[int] = None
    czas_od: Optional[datetime] = None
    czas_do: Optional[datetime] = None
    status: Optional[Literal["AKTYWNY", "PLANOWANY", "ZAPLANOWANY", "ZAKONCZONY", "ANULOWANY"]] = None


class AllocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_przydzialu: int
    id_lotu: int
    typ_operacji: str
    id_pasa: Optional[int] = None
    id_stanowiska: Optional[int] = None
    id_bramki: Optional[int] = None
    czas_od: datetime
    czas_do: datetime
    status: str
