from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

TASK_STATUS = Literal["NOWE", "PRZYPISANE", "W_TRAKCIE", "ZAKONCZONE", "WSTRZYMANE", "ANULOWANE"]
TASK_PRIORITY = Literal["NISKI", "SREDNI", "WYSOKI", "KRYTYCZNY"]


class TaskCreate(BaseModel):
    id_lotu: Optional[int] = None
    id_lotniska: int = 1
    tytul: str = Field(..., min_length=3, max_length=150)
    opis: Optional[str] = Field(default=None, max_length=500)
    typ: str = Field(..., min_length=2, max_length=40)
    priorytet: TASK_PRIORITY = "SREDNI"
    planowane_rozpoczecie: datetime
    planowane_zakonczenie: datetime
    status: TASK_STATUS = "NOWE"


class TaskUpdate(BaseModel):
    tytul: Optional[str] = None
    opis: Optional[str] = None
    typ: Optional[str] = None
    priorytet: Optional[TASK_PRIORITY] = None
    planowane_rozpoczecie: Optional[datetime] = None
    planowane_zakonczenie: Optional[datetime] = None
    rzeczywiste_rozpoczecie: Optional[datetime] = None
    rzeczywiste_zakonczenie: Optional[datetime] = None
    status: Optional[TASK_STATUS] = None


class TaskStatusUpdate(BaseModel):
    status: TASK_STATUS
    rzeczywiste_rozpoczecie: Optional[datetime] = None
    rzeczywiste_zakonczenie: Optional[datetime] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zadania: int
    id_lotu: Optional[int] = None
    id_lotniska: int
    tytul: str
    opis: Optional[str] = None
    typ: str
    priorytet: str
    planowane_rozpoczecie: datetime
    planowane_zakonczenie: datetime
    rzeczywiste_rozpoczecie: Optional[datetime] = None
    rzeczywiste_zakonczenie: Optional[datetime] = None
    status: str
    utworzyl_id: Optional[int] = None
    utworzono_at: datetime
