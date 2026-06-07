"""OpenRouteService routing provider (requires API key)."""

from __future__ import annotations

from .base import BaseRoutingProvider

_MSG = "OpenRouteService API key required — set OPENROUTESERVICE_API_KEY in .env"


class OpenRouteServiceProvider(BaseRoutingProvider):
    """Routing provider backed by the OpenRouteService API.

    All methods raise NotImplementedError until OPENROUTESERVICE_API_KEY is
    configured and the live HTTP calls are implemented.
    """

    def calculate_route(self, stops: list[str], optimize: bool = False) -> dict:
        raise NotImplementedError(_MSG)

    def estimate_miles(self, origin: str, destination: str) -> float:
        raise NotImplementedError(_MSG)

    def get_map_link(self, stops: list[str]) -> str:
        raise NotImplementedError(_MSG)
