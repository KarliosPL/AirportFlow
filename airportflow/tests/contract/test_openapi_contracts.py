from __future__ import annotations

import pytest

ALL_SERVICES = [
    ("api-gateway", ["/health", "/api/v1/health/cluster"]),
    ("identity-service", ["/health", "/api/v1/auth/login", "/api/v1/users", "/api/v1/roles"]),
    (
        "flight-service",
        [
            "/health",
            "/api/v1/flights",
            "/api/v1/flights/history/all",
            "/api/v1/airlines",
            "/api/v1/aircraft",
        ],
    ),
    (
        "infrastructure-service",
        [
            "/health",
            "/api/v1/airports",
            "/api/v1/runways",
            "/api/v1/stands",
            "/api/v1/gates",
        ],
    ),
    ("allocation-service", ["/health", "/api/v1/allocations"]),
    ("task-service", ["/health", "/api/v1/tasks", "/api/v1/tasks/{task_id}/status"]),
    ("personnel-service", ["/health", "/api/v1/shifts", "/api/v1/assignments"]),
    ("resource-service", ["/health", "/api/v1/resources", "/api/v1/reservations"]),
    (
        "reporting-audit-service",
        [
            "/health",
            "/api/v1/audit/events",
            "/api/v1/reports/dashboard",
            "/api/v1/reports/flights/export.csv",
        ],
    ),
]


@pytest.mark.parametrize("service_name,expected_paths", ALL_SERVICES)
def test_openapi_contract_exposes_required_endpoints(service_loader, service_name, expected_paths):
    mod = service_loader(service_name)
    schema = mod.app.openapi()
    assert schema["info"]["title"].startswith("AirportFlow")
    paths = schema["paths"]
    for p in expected_paths:
        assert p in paths, f"Brak wymaganego endpointu {p} w kontrakcie OpenAPI dla {service_name}"
