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
        user_data = resp.json()["user"]
        token = resp.json()["access_token"]
        assert user_data["nazwa_roli"] == "ADMIN"
        assert "telefon" not in user_data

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
        assert all("telefon" not in u for u in users.json())

        # Roles expose nazwa_roli
        roles = client.get("/api/v1/roles", headers={"Authorization": f"Bearer {token}"})
        assert roles.status_code == 200
        assert any(r["nazwa_roli"] == "ADMIN" for r in roles.json())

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
        planned_dep = now + timedelta(hours=3)
        planned_arr = now + timedelta(hours=5)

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
            },
        )
        assert forbidden.status_code == 403

        # Operator creates flight (strict 1:1 ERD contract - no typ_operacji/minuty_opoznienia/liczba_pasazerow)
        created = client.post(
            "/api/v1/flights",
            headers=op_headers,
            json={
                "numer_lotu": "LO777",
                "id_linii": 1,
                "id_samolotu": 1,
                "id_lotniska_wylotu": 1,
                "id_lotniska_przylotu": 4,
                "planowany_wylot": planned_dep.isoformat(),
                "planowany_przylot": planned_arr.isoformat(),
            },
        )
        assert created.status_code == 201
        created_data = created.json()
        fid = created_data["id_lotu"]
        assert created_data["kierunek_operacji"] == "ODLOT"
        assert created_data["minuty_opoznienia"] == 0
        assert "liczba_pasazerow" not in created_data

        # Update status with actual departure +25 min -> derived minuty_opoznienia and history record (FR-06, FR-19)
        upd = client.post(
            f"/api/v1/flights/{fid}/status",
            headers=op_headers,
            json={
                "status": "OPOZNIONY",
                "rzeczywisty_wylot": (planned_dep + timedelta(minutes=25)).isoformat(),
                "kod_opoznienia": "WX",
                "powod": "Silny wiatr",
            },
        )
        assert upd.status_code == 200
        upd_data = upd.json()
        assert upd_data["minuty_opoznienia"] == 25
        assert upd_data["kod_opoznienia"] == "WX"

        hist = client.get(f"/api/v1/flights/{fid}/history", headers=op_headers)
        assert hist.status_code == 200
        events = hist.json()
        assert len(events) >= 2
        latest = events[0]
        assert latest["nowa_wartosc"] == "OPOZNIONY"
        assert "stara_wartosc" in latest
        assert "czas_zdarzenia" in latest

        # All-flights history endpoint available for internal/ADMIN
        all_hist = client.get(
            "/api/v1/flights/history/all",
            headers={"X-Internal-Token": get_internal_service_token()},
        )
        assert all_hist.status_code == 200
        assert len(all_hist.json()) >= 2


def test_resource_reservation_conflict_detection(service_loader):
    mod = service_loader("resource-service")
    planner_headers = {"Authorization": f"Bearer {_token_for('PLANNER', user_id=4)}"}
    with TestClient(mod.app) as client:
        # List resources uses exact 1:1 ERD fields
        resources = client.get("/api/v1/resources", headers=planner_headers)
        assert resources.status_code == 200
        sample = resources.json()[0]
        assert "typ_zasobu" in sample
        assert "ostatni_przeglad" in sample
        assert "nazwa" not in sample
        assert "uwagi" not in sample

        # Create resource with typ_zasobu & ostatni_przeglad
        new_res = client.post(
            "/api/v1/resources",
            headers=planner_headers,
            json={
                "id_lotniska": 1,
                "typ_zasobu": "Holownik GSE",
                "nr_inwentarzowy": "GSE-TEST-999",
                "status": "DOSTEPNY",
                "ostatni_przeglad": "2026-10-01",
            },
        )
        assert new_res.status_code == 201
        assert new_res.json()["typ_zasobu"] == "Holownik GSE"
        assert new_res.json()["ostatni_przeglad"] == "2026-10-01"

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


def test_task_fr13_worker_isolation(service_loader, monkeypatch):
    task_mod = service_loader("task-service")
    worker_headers = {"Authorization": f"Bearer {_token_for('WORKER', user_id=5)}"}
    planner_headers = {"Authorization": f"Bearer {_token_for('PLANNER', user_id=4)}"}

    async def _fake_assigned(user_id: int) -> set[int]:
        return {3} if user_id == 5 else set()

    monkeypatch.setattr(task_mod, "_get_worker_assigned_task_ids", _fake_assigned)

    with TestClient(task_mod.app) as client:
        # Planner sees all seeded tasks and ERD SMALLINT priority fields
        all_tasks = client.get("/api/v1/tasks", headers=planner_headers)
        assert all_tasks.status_code == 200
        assert len(all_tasks.json()) >= 3
        first_task = all_tasks.json()[0]
        assert "typ_zadania" in first_task
        assert isinstance(first_task["priorytet"], int)
        assert 1 <= first_task["priorytet"] <= 4
        assert first_task["priorytet_etykieta"] in {"NISKI", "SREDNI", "WYSOKI", "KRYTYCZNY"}
        assert "planowany_start" in first_task
        assert "planowany_koniec" in first_task
        assert "tytul" not in first_task
        assert "opis" not in first_task

        # WORKER sees ONLY assigned task (#3) in list (FR-13)
        worker_tasks = client.get("/api/v1/tasks", headers=worker_headers)
        assert worker_tasks.status_code == 200
        assert [t["id_zadania"] for t in worker_tasks.json()] == [3]

        # WORKER gets 403 on unassigned task GET and status update (FR-13)
        assert client.get("/api/v1/tasks/1", headers=worker_headers).status_code == 403
        assert (
            client.post(
                "/api/v1/tasks/1/status",
                headers=worker_headers,
                json={"status": "W_TRAKCIE"},
            ).status_code
            == 403
        )

        # WORKER gets 200 on assigned task GET and status update
        assert client.get("/api/v1/tasks/3", headers=worker_headers).status_code == 200
        upd = client.post(
            "/api/v1/tasks/3/status",
            headers=worker_headers,
            json={"status": "W_TRAKCIE"},
        )
        assert upd.status_code == 200
        assert upd.json()["rzeczywisty_start"] is not None
        assert "rzeczywisty_koniec" in upd.json()


def test_reporting_audit_jsonl_store_and_masking(service_loader):
    audit_mod = service_loader("reporting-audit-service")
    worker_headers = {"Authorization": f"Bearer {_token_for('WORKER', user_id=5)}"}
    admin_headers = {"Authorization": f"Bearer {_token_for('ADMIN', user_id=1)}"}

    with TestClient(audit_mod.app) as client:
        # Health reports healthy with db_mode="jsonl"
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "healthy"
        assert health.json()["db_mode"] == "jsonl"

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
        admin_list = client.get("/api/v1/audit/events", headers=admin_headers)
        assert admin_list.status_code == 200
        assert any(e["typ_zdarzenia"] == "TestSensitiveMask" for e in admin_list.json())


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
                {"numer_stanowiska": "S3", "max_kategoria_icao": "C"},
            )
            raise AssertionError("Oczekiwano AllocationConflictError dla ICAO")
        except mod.AllocationConflictError as exc:
            assert "ICAO" in str(exc)


def test_personnel_shift_overlap_and_assignment(service_loader):
    mod = service_loader("personnel-service")
    planner_headers = {"Authorization": f"Bearer {_token_for('PLANNER', user_id=4)}"}
    with TestClient(mod.app) as client:
        base = datetime.utcnow().replace(minute=0, second=0, microsecond=0) + timedelta(days=5)
        s1 = client.post(
            "/api/v1/shifts",
            headers=planner_headers,
            json={
                "id_lotniska": 1,
                "id_uzytkownika": 5,
                "czas_rozpoczecia": base.isoformat(),
                "czas_zakonczenia": (base + timedelta(hours=8)).isoformat(),
                "status": "ZAPLANOWANA",
            },
        )
        assert s1.status_code == 201
        s1_data = s1.json()
        assert "czas_rozpoczecia" in s1_data
        assert "czas_zakonczenia" in s1_data
        assert "nazwa_zmiany" not in s1_data

        # Overlapping shift for same user rejected with 409
        s2 = client.post(
            "/api/v1/shifts",
            headers=planner_headers,
            json={
                "id_lotniska": 1,
                "id_uzytkownika": 5,
                "czas_rozpoczecia": (base + timedelta(hours=4)).isoformat(),
                "czas_zakonczenia": (base + timedelta(hours=10)).isoformat(),
                "status": "ZAPLANOWANA",
            },
        )
        assert s2.status_code == 409

        # N:M task assignment creation & lookup
        a1 = client.post(
            "/api/v1/assignments",
            headers=planner_headers,
            json={
                "id_zadania": 99,
                "id_uzytkownika": 5,
                "rola_w_zadaniu": "Technik naziemny",
            },
        )
        assert a1.status_code == 201
        assert a1.json()["id_zadania"] == 99
        assert a1.json()["id_uzytkownika"] == 5

        listed = client.get(
            "/api/v1/assignments?id_uzytkownika=5",
            headers=planner_headers,
        )
        assert listed.status_code == 200
        assert any(a["id_zadania"] == 99 for a in listed.json())
