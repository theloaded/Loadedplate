"""Manual (no-API) routing provider using simple heuristics."""

from __future__ import annotations

from .base import BaseRoutingProvider


class ManualRoutingProvider(BaseRoutingProvider):
    """Fallback routing that requires no external API.

    Estimates are rough heuristics — 4.5 miles and 12 minutes per stop.
    The map link is a Google Maps directions URL built from the stop list.
    """

    def calculate_route(self, stops: list[str], optimize: bool = False) -> dict:
        """Return a heuristic route dict for the given stop list."""
        return {
            "stops": stops,
            "estimated_miles": len(stops) * 4.5,
            "estimated_minutes": len(stops) * 12,
            "provider": "manual",
            "optimized": False,
            "map_link": self.get_map_link(stops),
        }

    def estimate_miles(self, origin: str, destination: str) -> float:
        """Return a placeholder mileage estimate (5.0 miles)."""
        return 5.0

    def get_map_link(self, stops: list[str]) -> str:
        """Build a Google Maps directions URL from the stop list."""
        encoded_stops = "/".join(stop.replace(" ", "+") for stop in stops)
        return f"https://www.google.com/maps/dir/{encoded_stops}"
