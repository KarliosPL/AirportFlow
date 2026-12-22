from __future__ import annotations

from airportflow_common.http_client import CircuitBreaker
from airportflow_common.logging_utils import mask_email, mask_sensitive, mask_text


def test_mask_email():
    assert mask_email("jan.kowalski@airportflow.pl") == "j***@airportflow.pl"


def test_mask_bearer_token_in_text():
    raw = "Auth header Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.abc.def"
    masked = mask_text(raw)
    assert "eyJhbGciOiJIUzI1NiJ9" not in masked
    assert "[REDACTED]" in masked


def test_mask_sensitive_nested_dict():
    payload = {
        "email": "admin@airportflow.pl",
        "password": "MySecretPassword!",
        "nested": {"access_token": "tok_12345", "flight": "LO381"},
    }
    sanitized = mask_sensitive(payload)
    assert sanitized["email"] == "a***@airportflow.pl"
    assert sanitized["password"] == "[REDACTED]"
    assert sanitized["nested"]["access_token"] == "[REDACTED]"
    assert sanitized["nested"]["flight"] == "LO381"


def test_circuit_breaker_transitions():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.0)
    assert cb.state == "CLOSED"
    assert cb.allow_request() is True
    cb.record_failure()
    assert cb.state == "CLOSED"
    cb.record_failure()
    assert cb.state == "OPEN"
    # Po czasie odnowienia (tu 0.0s) przechodzi do HALF_OPEN
    assert cb.allow_request() is True
    assert cb.state == "HALF_OPEN"
    cb.record_success()
    assert cb.state == "CLOSED"
