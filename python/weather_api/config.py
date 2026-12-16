from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_FORECAST_API_BASE = "https://api.forecast.io/forecast"
DEFAULT_GEOCODE_API_BASE = "https://maps.googleapis.com/maps/api/geocode/json"


@dataclass(frozen=True)
class Settings:
    google_geocode_key: str
    forecast_api_key: str
    forecast_api_base: str = DEFAULT_FORECAST_API_BASE
    geocode_api_base: str = DEFAULT_GEOCODE_API_BASE
    timeout_s: float = 10.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            google_geocode_key=os.environ.get("GOOGLE_GEOCODE_KEY", ""),
            forecast_api_key=os.environ.get("FORECAST_API_KEY", ""),
            forecast_api_base=os.environ.get("FORECAST_API_BASE") or DEFAULT_FORECAST_API_BASE,
            geocode_api_base=os.environ.get("GEOCODE_API_BASE") or DEFAULT_GEOCODE_API_BASE,
        )
