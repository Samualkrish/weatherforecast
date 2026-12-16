from __future__ import annotations

from typing import Any

import requests
from flask import Flask, jsonify, request

from .config import Settings
from .forecast import UpstreamError, fetch_forecast
from .geocode import GeocodeError, geocode

FIELDS = ("street", "city", "state", "degree")


def _missing_fields_response():
    return (
        jsonify(
            {
                "errorCode": "404",
                "errorMessage": "The necessary fields are missing",
                "fields": "address and degree needed",
            }
        ),
        404,
    )


def _unavailable_response():
    return (
        jsonify({"errorCode": "502", "errorMessage": "Weather service unavailable"}),
        502,
    )


def create_app(settings: Settings | None = None, session: Any | None = None) -> Flask:
    app = Flask(__name__)
    app.json.sort_keys = False
    cfg = settings if settings is not None else Settings.from_env()
    http = session if session is not None else requests.Session()

    @app.get("/api/forecast")
    def forecast():
        values = {name: (request.args.get(name) or "").strip() for name in FIELDS}
        if not all(values.values()):
            return _missing_fields_response()
        try:
            lat, lng = geocode(values["street"], values["city"], values["state"], cfg, http)
        except GeocodeError:
            return _missing_fields_response()
        try:
            data = fetch_forecast(lat, lng, values["degree"], cfg, http)
        except UpstreamError:
            return _unavailable_response()
        return jsonify(data), 200

    return app
