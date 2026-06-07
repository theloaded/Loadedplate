"""Abstract base class for routing providers."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseRoutingProvider(ABC):
    """Common interface for all routing/mapping back-ends."""

    @abstractmethod
    def calculate_route(self, stops: list[str], optimize: bool = False) -> dict:
        """Calculate a route through the given stops.

        Args:
            stops: Ordered list of address strings.
            optimize: If True, reorder stops for shortest path.

        Returns:
            A dict containing at minimum:
                stops, estimated_miles, estimated_minutes, provider,
                optimized, map_link
        """
        ...

    @abstractmethod
    def estimate_miles(self, origin: str, destination: str) -> float:
        """Return estimated driving distance in miles between two addresses."""
        ...

    @abstractmethod
    def get_map_link(self, stops: list[str]) -> str:
        """Return a shareable map URL for the given stop list."""
        ...
