"""Google Maps routing provider (requires API key)."""

from __future__ import annotations

from .base import BaseRoutingProvider

_MSG = "Google Maps API key required — set GOOGLE_MAPS_API_KEY in .env"


class GoogleMapsRoutingProvider(BaseRoutingProvider):
    """Routing provider backed by the Google Maps Directions API.

    All methods raise NotImplementedError until GOOGLE_MAPS_API_KEY is
    configured and the live HTTP calls are implemented.
    """

    def calculate_route(self, stops: list[str], optimize: bool = False) -> dict:
        raise NotImplementedError(_MSG)

    def estimate_miles(self, origin: str, destination: str) -> float:
        raise NotImplementedError(_MSG)

    def get_map_link(self, stops: list[str]) -> str:
        raise NotImplementedError(_MSG)
