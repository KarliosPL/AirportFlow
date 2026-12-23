"""Odporny klient HTTP miedzy mikroserwisami z timeoutami, retry i Circuit Breaker (R-07)."""

from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, Optional

import httpx


class CircuitBreakerOpenError(RuntimeError):
    """Rzucany gdy Circuit Breaker jest otwarty z powodu powtarzajacych sie bledow uslugi."""


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 15.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failure_count = 0
        self.opened_at: Optional[float] = None
        self.state = "CLOSED"  # CLOSED | OPEN | HALF_OPEN

    def allow_request(self) -> bool:
        if self.state == "CLOSED":
            return True
        if self.state == "OPEN":
            if self.opened_at is not None and (time.monotonic() - self.opened_at) >= self.recovery_timeout:
                self.state = "HALF_OPEN"
                return True
            return False
        return True  # HALF_OPEN

    def record_success(self) -> None:
        self.failure_count = 0
        self.opened_at = None
        self.state = "CLOSED"

    def record_failure(self) -> None:
        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            self.opened_at = time.monotonic()


class ResilientServiceClient:
    """Klient REST HTTP/JSON dla komunikacji wewnatrz sieci mikroserwisow."""

    def __init__(
        self,
        timeout: float = 4.0,
        retries: int = 2,
        failure_threshold: int = 3,
        recovery_timeout: float = 15.0,
    ) -> None:
        self.timeout = timeout
        self.retries = retries
        self._breakers: Dict[str, CircuitBreaker] = {}
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._client: Optional[httpx.AsyncClient] = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
        self._client = None

    def _breaker_for(self, base_url: str) -> CircuitBreaker:
        if base_url not in self._breakers:
            self._breakers[base_url] = CircuitBreaker(
                failure_threshold=self.failure_threshold,
                recovery_timeout=self.recovery_timeout,
            )
        return self._breakers[base_url]

    def breaker_status(self) -> Dict[str, str]:
        return {url: cb.state for url, cb in self._breakers.items()}

    async def request(
        self,
        method: str,
        base_url: str,
        path: str,
        *,
        headers: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Any] = None,
        allow_404: bool = False,
    ) -> httpx.Response:
        breaker = self._breaker_for(base_url)
        if not breaker.allow_request():
            raise CircuitBreakerOpenError(f"Circuit breaker OPEN dla uslugi {base_url}")

        url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
        last_exc: Optional[Exception] = None
        client = self._get_client()

        for attempt in range(self.retries + 1):
            try:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                    json=json_body,
                )
                if response.status_code >= 500:
                    breaker.record_failure()
                    if attempt < self.retries:
                        await asyncio.sleep(0.1 * (2 ** attempt))
                        continue
                else:
                    breaker.record_success()
                if allow_404 and response.status_code == 404:
                    return response
                return response
            except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError) as exc:
                last_exc = exc
                breaker.record_failure()
                if attempt < self.retries:
                    await asyncio.sleep(0.1 * (2 ** attempt))
                    continue
                raise

        if last_exc is not None:
            raise last_exc
        raise RuntimeError(f"Nieoczekiwany blad wywolania {url}")
