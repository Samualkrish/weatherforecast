"""Runtime configuration for the weather API, read from the environment."""
from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass

DEFAULT_FORECAST_API_BASE = "https://api.pirateweather.net/forecast"
DEFAULT_TIMEOUT_S = 15.0


@dataclass(frozen=True)
class Config:
    google_api_key: str
    forecast_api_key: str
    forecast_api_base: str
    timeout_s: float


def load_config(env: Mapping[str, str] | None = None) -> Config:
    """Build a Config from ``env`` (``os.environ`` by default)."""
    source = os.environ if env is None else env
    base = (source.get("FORECAST_API_BASE") or DEFAULT_FORECAST_API_BASE).strip().rstrip("/")
    raw_timeout = (source.get("HTTP_TIMEOUT_S") or "").strip()
    try:
        timeout = float(raw_timeout) if raw_timeout else DEFAULT_TIMEOUT_S
    except ValueError:
        timeout = DEFAULT_TIMEOUT_S
    if timeout <= 0:
        timeout = DEFAULT_TIMEOUT_S
    return Config(
        google_api_key=source.get("GOOGLE_GEOCODING_API_KEY", "") or "",
        forecast_api_key=source.get("FORECAST_API_KEY", "") or "",
        forecast_api_base=base or DEFAULT_FORECAST_API_BASE,
        timeout_s=timeout,
    )


# --- Backward compatibility -------------------------------------------------
# ``weather_api.forecast`` and ``weather_api.geocode`` (owned by another task)
# still import ``Settings``. Kept unchanged so those modules keep importing.

LEGACY_FORECAST_API_BASE = "https://api.forecast.io/forecast"
DEFAULT_GEOCODE_API_BASE = "https://maps.googleapis.com/maps/api/geocode/json"


@dataclass(frozen=True)
class Settings:
    google_geocode_key: str
    forecast_api_key: str
    forecast_api_base: str = LEGACY_FORECAST_API_BASE
    geocode_api_base: str = DEFAULT_GEOCODE_API_BASE
    timeout_s: float = 10.0

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            google_geocode_key=os.environ.get("GOOGLE_GEOCODE_KEY", ""),
            forecast_api_key=os.environ.get("FORECAST_API_KEY", ""),
            forecast_api_base=os.environ.get("FORECAST_API_BASE") or DEFAULT_FORECAST_API_BASE,
            geocode_api_base=os.environ.get("GEOCODE_API_BASE") or DEFAULT_GEOCODE_API_BASE,
            timeout_s=float(os.environ.get("HTTP_TIMEOUT_S") or 10.0),
        )
