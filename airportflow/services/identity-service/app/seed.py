from __future__ import annotations

from sqlalchemy.orm import Session

from airportflow_common.security import hash_password

from .models import Role, Uzytkownik

DEFAULT_ROLES = [
    ("ADMIN", 100, "Administrator systemu, kont, rol i konfiguracji"),
    ("MANAGER", 80, "Kierownik operacyjny lotniska"),
    ("OPERATOR", 60, "Operator / dyspozytor operacji lotniczych"),
    ("PLANNER", 50, "Planista zmian personelu i zasobow naziemnych"),
    ("WORKER", 20, "Pracownik operacyjny / obsluga naziemna"),
]

# Konta demonstracyjne zgodne z ograniczeniem C-03 (brak danych rzeczywistych)
DEMO_USERS = [
    ("admin@airportflow.pl", "Admin123!", "ADMIN", "Marek", "Kowalski", "Administrator IT"),
    ("kierownik@airportflow.pl", "Manager123!", "MANAGER", "Anna", "Nowak", "Kierownik Operacyjny"),
    ("operator@airportflow.pl", "Operator123!", "OPERATOR", "Piotr", "Wisniewski", "Starszy Dyspozytor"),
    ("planista@airportflow.pl", "Planner123!", "PLANNER", "Katarzyna", "Zielinska", "Planista Zasobow GSE"),
    ("pracownik@airportflow.pl", "Worker123!", "WORKER", "Tomasz", "Lewandowski", "Technik Obslugi Naziemnej"),
    ("pracownik2@airportflow.pl", "Worker123!", "WORKER", "Jakub", "Kaminski", "Operator Ciagnika Pushback"),
]


def seed_identity(db: Session) -> None:
    role_map = {}
    for nazwa_roli, poziom, opis in DEFAULT_ROLES:
        existing = db.query(Role).filter(Role.nazwa_roli == nazwa_roli).first()
        if not existing:
            existing = Role(nazwa_roli=nazwa_roli, poziom_uprawnien=poziom, opis=opis)
            db.add(existing)
            db.flush()
        role_map[nazwa_roli] = existing

    for email, password, role_name, imie, nazwisko, stanowisko in DEMO_USERS:
        if not db.query(Uzytkownik).filter(Uzytkownik.email == email).first():
            db.add(
                Uzytkownik(
                    email=email,
                    haslo_hash=hash_password(password),
                    id_roli=role_map[role_name].id_roli,
                    id_lotniska=1,
                    imie=imie,
                    nazwisko=nazwisko,
                    stanowisko=stanowisko,
                    aktywny=True,
                )
            )
    db.commit()
