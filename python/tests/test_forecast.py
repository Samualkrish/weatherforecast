import pytest
import requests

from weather_api.config import Settings
from weather_api.forecast import UpstreamError, fetch_forecast, units_for

S = Settings(google_geocode_key="gk", forecast_api_key="fk", forecast_api_base="http://f/forecast")
PAYLOAD = {"currently": {"summary": "Clear"}, "hourly": {"data": []}, "daily": {"data": []}, "timezone": "UTC"}


class Resp:
    def __init__(self, data=None, status=200, bad_json=False):
        self.data, self.status_code, self.bad_json = data, status, bad_json

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("boom")

    def json(self):
        if self.bad_json:
            raise ValueError("bad")
        return self.data


class Session:
    def __init__(self, resp=None, exc=None):
        self.resp, self.exc, self.calls = resp, exc, []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params, timeout))
        if self.exc:
            raise self.exc
        return self.resp


def test_units_for():
    assert units_for("C") == "si"
    assert units_for("F") == "us"
    assert units_for("x") == "us"


def test_url_order_params_and_passthrough():
    s = Session(Resp(PAYLOAD))
    out = fetch_forecast(34.5, -118.25, "C", S, s)
    assert out == PAYLOAD
    url, params, timeout = s.calls[0]
    assert url == "http://f/forecast/fk/34.5,-118.25"
    assert params == {"units": "si", "exclude": "flags"}
    assert timeout == 10.0


def test_fahrenheit_units():
    s = Session(Resp(PAYLOAD))
    fetch_forecast(1.0, 2.0, "F", S, s)
    assert s.calls[0][1]["units"] == "us"


@pytest.mark.parametrize(
    "session",
    [
        Session(Resp(status=503)),
        Session(exc=requests.Timeout()),
        Session(exc=requests.ConnectionError()),
        Session(Resp(bad_json=True)),
    ],
)
def test_upstream_errors(session):
    with pytest.raises(UpstreamError):
        fetch_forecast(1.0, 2.0, "F", S, session)
