from __future__ import annotations

from typing import Any, Dict, Optional

from airportflow_common.config import Settings
from airportflow_common.http_client import ResilientServiceClient
from airportflow_common.security import get_internal_service_token


class FlightClient:
    """Klient REST do weryfikacji istnienia i parametrow lotu w flight-service."""

    def __init__(self, settings: Settings, http: ResilientServiceClient) -> None:
        self.base_url = settings.service_urls["flight"]
        self.http = http

    async def get_flight(self, flight_id: int) -> Optional[Dict[str, Any]]:
        headers = {"X-Internal-Token": get_internal_service_token()}
        resp = await self.http.request(
            "GET", self.base_url, f"/api/v1/flights/{flight_id}", headers=headers, allow_404=True
        )
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()


class InfraClient:
    """Klient REST do weryfikacji zasobow infrastrukturalnych w infrastructure-service."""

    def __init__(self, settings: Settings, http: ResilientServiceClient) -> None:
        self.base_url = settings.service_urls["infrastructure"]
        self.http = http

    async def list_resource(self, kind: str) -> list:
        headers = {"X-Internal-Token": get_internal_service_token()}
        resp = await self.http.request("GET", self.base_url, f"/api/v1/{kind}", headers=headers)
        resp.raise_for_status()
        return resp.json()
