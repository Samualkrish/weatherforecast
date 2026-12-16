from __future__ import annotations

from typing import Any

import requests

from .config import Settings


class GeocodeError(Exception):
    """The address could not be resolved to coordinates."""


def geocode(
    street: str, city: str, state: str, settings: Settings, session: Any
) -> tuple[float, float]:
    try:
        resp = session.get(
            settings.geocode_api_base,
            params={"address": f"{street},{city},{state}", "key": settings.google_geocode_key},
            timeout=settings.timeout_s,
        )
        resp.raise_for_status()
        data = resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise GeocodeError(f"geocoding request failed: {exc}") from exc

    if not isinstance(data, dict) or data.get("status") != "OK":
        status = data.get("status") if isinstance(data, dict) else "invalid"
        raise GeocodeError(f"geocoding status {status}")
    try:
        location = data["results"][0]["geometry"]["location"]
        return float(location["lat"]), float(location["lng"])
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise GeocodeError("geocoding response missing location") from exc
