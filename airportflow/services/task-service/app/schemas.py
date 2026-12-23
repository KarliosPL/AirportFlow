from __future__ import annotations

from datetime import datetime
from typing import Dict, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

TASK_STATUS = Literal["NOWE", "PRZYPISANE", "W_TRAKCIE", "ZAKONCZONE", "WSTRZYMANE", "ANULOWANE"]
PRIORITY_LABELS: Dict[int, str] = {1: "NISKI", 2: "SREDNI", 3: "WYSOKI", 4: "KRYTYCZNY"}


class TaskCreate(BaseModel):
    id_lotu: Optional[int] = None
    id_lotniska: int = 1
    typ_zadania: str = Field(..., min_length=2, max_length=40)
    priorytet: int = Field(default=2, ge=1, le=4)
    planowany_start: datetime
    planowany_koniec: datetime
    status: TASK_STATUS = "NOWE"


class TaskUpdate(BaseModel):
    id_lotu: Optional[int] = None
    id_lotniska: Optional[int] = None
    typ_zadania: Optional[str] = Field(default=None, min_length=2, max_length=40)
    priorytet: Optional[int] = Field(default=None, ge=1, le=4)
    planowany_start: Optional[datetime] = None
    planowany_koniec: Optional[datetime] = None
    rzeczywisty_start: Optional[datetime] = None
    rzeczywisty_koniec: Optional[datetime] = None
    status: Optional[TASK_STATUS] = None


class TaskStatusUpdate(BaseModel):
    status: TASK_STATUS
    rzeczywisty_start: Optional[datetime] = None
    rzeczywisty_koniec: Optional[datetime] = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id_zadania: int
    id_lotu: Optional[int] = None
    id_lotniska: int
    typ_zadania: str
    priorytet: int
    priorytet_etykieta: str
    planowany_start: datetime
    planowany_koniec: datetime
    rzeczywisty_start: Optional[datetime] = None
    rzeczywisty_koniec: Optional[datetime] = None
    status: str
