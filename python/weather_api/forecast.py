from __future__ import annotations

from typing import Any

import requests

from .config import Settings


class UpstreamError(Exception):
    """The forecast provider failed (network, HTTP status or invalid JSON)."""


def units_for(degree: str) -> str:
    return "si" if degree == "C" else "us"


def fetch_forecast(
    lat: float, lng: float, degree: str, settings: Settings, session: Any
) -> dict:
    url = f"{settings.forecast_api_base.rstrip('/')}/{settings.forecast_api_key}/{lat},{lng}"
    try:
        resp = session.get(
            url,
            params={"units": units_for(degree), "exclude": "flags"},
            timeout=settings.timeout_s,
        )
        resp.raise_for_status()
        return resp.json()
    except (requests.RequestException, ValueError) as exc:
        raise UpstreamError(f"forecast request failed: {type(exc).__name__}") from exc
