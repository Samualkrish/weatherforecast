"""Upstream clients: Google geocoding and a Forecast.io-compatible forecast API.

Uses only the standard library (``urllib``). API keys are never logged and are
never included in raised error messages.
"""
from __future__ import annotations

import json
import socket
import urllib.error
import urllib.parse
import urllib.request

from .config import Config

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
VALID_UNITS = frozenset({"us", "si"})


class UpstreamError(Exception):
    """An upstream service is unavailable, misconfigured or answered badly."""


def _get(url: str, timeout: float, what: str) -> str:
    """GET ``url`` and return the decoded body; raise UpstreamError on failure.

    Error messages name the service only, never the URL (it holds the key).
    """
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            status = getattr(resp, "status", None)
            if status is None:
                status = resp.getcode()
            if status is not None and not 200 <= int(status) < 300:
                raise UpstreamError(f"{what} answered HTTP {status}")
            raw = resp.read()
    except UpstreamError:
        raise
    except urllib.error.HTTPError as exc:
        raise UpstreamError(f"{what} answered HTTP {exc.code}") from None
    except (urllib.error.URLError, socket.timeout, TimeoutError, OSError, ValueError):
        raise UpstreamError(f"{what} unreachable") from None
    if isinstance(raw, bytes):
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            raise UpstreamError(f"{what} returned undecodable body") from None
    return str(raw)


def geocode(address: str, cfg: Config) -> tuple[float, float] | None:
    """Resolve ``address`` to ``(lat, lng)``; ``None`` when nothing is found."""
    if not cfg.google_api_key:
        raise UpstreamError("geocoding key not configured")
    query = urllib.parse.urlencode({"address": address, "key": cfg.google_api_key})
    body = _get(f"{GEOCODE_URL}?{query}", cfg.timeout_s, "geocoder")
    try:
        data = json.loads(body)
    except ValueError:
        raise UpstreamError("geocoder returned invalid JSON") from None
    if not isinstance(data, dict):
        raise UpstreamError("geocoder returned unexpected JSON")
    status = data.get("status")
    results = data.get("results")
    if status == "ZERO_RESULTS":
        return None
    if status != "OK":
        raise UpstreamError(f"geocoder status {status!r}")
    if not results:
        return None
    try:
        loc = results[0]["geometry"]["location"]
        return float(loc["lat"]), float(loc["lng"])
    except (KeyError, IndexError, TypeError, ValueError):
        raise UpstreamError("geocoder returned malformed result") from None


def fetch_forecast(lat: float, lng: float, units: str, cfg: Config) -> str:
    """Return the provider's raw JSON body for ``lat,lng`` in ``units``."""
    if units not in VALID_UNITS:
        raise ValueError("units must be 'us' or 'si'")
    if not cfg.forecast_api_key:
        raise UpstreamError("forecast key not configured")
    key = urllib.parse.quote(cfg.forecast_api_key, safe="")
    query = urllib.parse.urlencode({"units": units, "exclude": "flags"})
    url = f"{cfg.forecast_api_base}/forecast/{key}/{lat},{lng}?{query}"
    body = _get(url, cfg.timeout_s, "forecast provider")
    try:
        json.loads(body)
    except ValueError:
        raise UpstreamError("forecast provider returned invalid JSON") from None
    return body
