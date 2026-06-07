"""Factory function to instantiate the configured routing provider."""

from __future__ import annotations

from .base import BaseRoutingProvider
from .google_maps import GoogleMapsRoutingProvider
from .manual import ManualRoutingProvider
from .openrouteservice import OpenRouteServiceProvider


def get_routing_provider(settings) -> BaseRoutingProvider:
    """Return the appropriate routing provider based on settings.

    Falls back to ManualRoutingProvider for any unrecognised value.
    """
    if settings.routing_provider == "google_maps":
        return GoogleMapsRoutingProvider()
    elif settings.routing_provider == "openrouteservice":
        return OpenRouteServiceProvider()
    else:
        return ManualRoutingProvider()
