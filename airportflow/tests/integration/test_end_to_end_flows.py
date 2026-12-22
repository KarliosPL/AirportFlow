from __future__ import annotations

from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from airportflow_common.security import create_access_token, get_internal_service_token


def _token_for(role: str, user_id: int = 1, email: str = "test@airportflow.pl") -> str:
    return create_access_token(
        subject=str(user_id),
        email=email,
        role=role,
        full_name=f"User {role}",
        secret="airportflow-dev-secret-change-in-production-2026",
    )


def test_identity_auth_and_rbac(service_loader):
    mod = service_loader("identity-service")
    with TestClient(mod.app) as client:
        # Anonymous access rejected (NFR-03)
        assert client.get("/api/v1/users").status_code == 401

        # Valid login returns JWT token
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@airportflow.pl", "password": "Admin123!"},
        )
        assert resp.status_code == 200
        token = resp.json()["access_token"]
        assert resp.json()["user"]["nazwa_roli"] == "ADMIN"

        # Invalid password rejected
        bad = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@airportflow.pl", "password": "WrongPassword"},
        )
        assert bad.status_code == 401

        # Admin lists users
        users = client.get("/api/v1/users", headers={"Authorization": f"Bearer {token}"})
        assert users.status_code == 200
        assert len(users.json()) >= 5

        # Worker cannot list users (NFR-04)
        w_tok = _token_for("WORKER", user_id=5)
        assert client.get("/api/v1/users", headers={"Authorization": f"Bearer {w_tok}"}).status_code == 403


def test_flight_lifecycle_and_history(service_loader):
    mod = service_loader("flight-service")
    op_headers = {"Authorization": f"Bearer {_token_for('OPERATOR', user_id=3)}"}
    worker_headers = {"Authorization": f"Bearer {_token_for('WORKER', user_id=5)}"}

    with TestClient(mod.app) as client:
        assert client.get("/api/v1/flights").status_code == 401

        now = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
        # Worker cannot create flight (NFR-04)
        forbidden = client.post(
            "/api/v1/flights",
            headers=worker_headers,
            json={
                "numer_lotu": "LO999",
                "id_linii": 1,
                "id_samolotu": 1,
                "id_lotniska_wylotu": 1,
                "id_lotniska_przylotu": 4,
                "planowany_wylot": (now + timedelta(hours=2)).isoformat(),
                "planowany_przylot": (now + timedelta(hours=4)).isoformat(),
                "liczba_pasazerow": 100,
            },
        )
        assert forbidden.status_code == 403

        # Operator creates flight
        created = client.post(
            "/api/v1/flights",
            headers=op_headers,
            json={
                "numer_lotu": "LO777",
                "id_linii": 1,
                "id_samolotu": 1,
                "id_lotniska_wylotu": 1,
                "id_lotniska_przylotu": 4,
                "planowany_wylot": (now + timedelta(hours=3)).isoformat(),
                "planowany_przylot": (now + timedelta(hours=5)).isoformat(),
                "liczba_pasazerow": 150,
            },
        )
        assert created.status_code == 201
        fid = created.json()["id_lotu"]

        # Update status -> history record generated (FR-06, FR-19)
        upd = client.post(
            f"/api/v1/flights/{fid}/status",
            headers=op_headers,
            json={"status": "OPOZNIONY", "minuty_opoznienia": 25, "kod_opoznienia": "WX", "powod": "Silny wiatr"},
        )
        assert upd.status_code == 200
        hist = client.get(f"/api/v1/flights/{fid}/history", headers=op_headers)
        assert hist.status_code == 200
        assert len(hist.json()) == 2
        assert hist.json()[0]["wartosc_nowa"] == "OPOZNIONY"


def test_resource_reservation_conflict_detection(service_loader):
    mod = service_loader("resource-service")
    planner_headers = {"Authorization": f"Bearer {_token_for('PLANNER', user_id=4)}"}
    with TestClient(mod.app) as client:
        base = datetime.utcnow().replace(minute=0, second=0, microsecond=0) + timedelta(days=2)
        # First reservation succeeds
        r1 = client.post(
            "/api/v1/reservations",
            headers=planner_headers,
            json={
                "id_zasobu": 1,
                "id_zadania": 1,
                "czas_od": base.isoformat(),
                "czas_do": (base + timedelta(hours=2)).isoformat(),
            },
        )
        assert r1.status_code == 201

        # Overlapping reservation blocked (FR-17, R-03)
        r2 = client.post(
            "/api/v1/reservations",
            headers=planner_headers,
            json={
                "id_zasobu": 1,
                "id_zadania": 2,
                "czas_od": (base + timedelta(hours=1)).isoformat(),
                "czas_do": (base + timedelta(hours=3)).isoformat(),
            },
        )
        assert r2.status_code == 409

        # Resource #5 is in SERWIS -> blocked
        r3 = client.post(
            "/api/v1/reservations",
            headers=planner_headers,
            json={
                "id_zasobu": 5,
                "id_zadania": 2,
                "czas_od": base.isoformat(),
                "czas_do": (base + timedelta(hours=1)).isoformat(),
            },
        )
        assert r3.status_code == 409


def test_task_worker_status_update_and_audit_masking(service_loader):
    task_mod = service_loader("task-service")
    worker_headers = {"Authorization": f"Bearer {_token_for('WORKER', user_id=5)}"}
    with TestClient(task_mod.app) as client:
        resp = client.post(
            "/api/v1/tasks/3/status",
            headers=worker_headers,
            json={"status": "W_TRAKCIE"},
        )
        assert resp.status_code == 200
        assert resp.json()["rzeczywiste_rozpoczecie"] is not None

    audit_mod = service_loader("reporting-audit-service")
    admin_headers = {"Authorization": f"Bearer {_token_for('ADMIN', user_id=1)}"}
    with TestClient(audit_mod.app) as client:
        ing = client.post(
            "/api/v1/audit/events",
            headers={"X-Internal-Token": get_internal_service_token()},
            json={
                "event_type": "TestSensitiveMask",
                "source_service": "identity-service",
                "entity_type": "Uzytkownik",
                "actor_email": "secret.person@airportflow.pl",
                "actor_role": "ADMIN",
                "summary": "Test maskowania",
                "details": {"password": "should_not_appear", "ok": True},
            },
        )
        assert ing.status_code == 201
        data = ing.json()
        assert data["email_aktora"] == "s***@airportflow.pl"
        assert "should_not_appear" not in data["szczegoly_json"]

        # Worker cannot read audit log (NFR-04)
        assert client.get("/api/v1/audit/events", headers=worker_headers).status_code == 403
        assert client.get("/api/v1/audit/events", headers=admin_headers).status_code == 200


def test_allocation_conflict_validator_and_icao_check(service_loader):
    mod = service_loader("allocation-service")

    with mod.SessionLocal() as db:
        mod.Base.metadata.create_all(bind=mod.engine)
        mod.seed_allocations(db)
        base = datetime.utcnow().replace(minute=0, second=0, microsecond=0)
        # Overlap with seeded allocation #1 (pas=1, stanowisko=2, bramka=2)
        try:
            mod.validate_no_conflicts(
                db,
                czas_od=base + timedelta(minutes=15),
                czas_do=base + timedelta(minutes=45),
                id_pasa=1,
                id_stanowiska=None,
                id_bramki=None,
            )
            raise AssertionError("Oczekiwano AllocationConflictError")
        except mod.AllocationConflictError as exc:
            assert "Konflikt czasowy" in str(exc)

        # Incompatible ICAO category (E aircraft on C stand)
        try:
            mod.validate_stand_icao_compatibility(
                {"samolot_kategoria_icao": "E"},
                {"numer": "S3", "max_kategoria_icao": "C"},
            )
            raise AssertionError("Oczekiwano AllocationConflictError dla ICAO")
        except mod.AllocationConflictError as exc:
            assert "ICAO" in str(exc)
