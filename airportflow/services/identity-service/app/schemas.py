from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=4)


class RoleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_roli: int
    nazwa: str
    poziom_uprawnien: int
    opis: Optional[str] = None


class UserOut(BaseModel):
    id_uzytkownika: int
    id_roli: int
    nazwa_roli: str
    id_lotniska: Optional[int] = None
    email: str
    imie: str
    nazwisko: str
    stanowisko: Optional[str] = None
    telefon: Optional[str] = None
    aktywny: bool
    utworzono_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut
    permissions: List[str]


class UserCreateRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    imie: str = Field(..., min_length=2, max_length=80)
    nazwisko: str = Field(..., min_length=2, max_length=80)
    id_roli: int
    id_lotniska: Optional[int] = 1
    stanowisko: Optional[str] = None
    telefon: Optional[str] = None
    aktywny: bool = True


class UserUpdateRequest(BaseModel):
    imie: Optional[str] = Field(default=None, min_length=2, max_length=80)
    nazwisko: Optional[str] = Field(default=None, min_length=2, max_length=80)
    id_roli: Optional[int] = None
    id_lotniska: Optional[int] = None
    stanowisko: Optional[str] = None
    telefon: Optional[str] = None
    aktywny: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class AccountSettingsRequest(BaseModel):
    imie: Optional[str] = Field(default=None, min_length=2, max_length=80)
    nazwisko: Optional[str] = Field(default=None, min_length=2, max_length=80)
    telefon: Optional[str] = None
    obecne_haslo: Optional[str] = None
    nowe_haslo: Optional[str] = Field(default=None, min_length=6, max_length=128)
