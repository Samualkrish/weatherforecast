import pytest
import requests

from weather_api.config import Settings
from weather_api.geocode import GeocodeError, geocode

S = Settings(google_geocode_key="gk", forecast_api_key="fk", geocode_api_base="http://g/json")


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


def test_ok_returns_floats_and_sends_params():
    data = {"status": "OK", "results": [{"geometry": {"location": {"lat": "34.02", "lng": -118.28}}}]}
    s = Session(Resp(data))
    assert geocode("1 Main", "LA", "CA", S, s) == (34.02, -118.28)
    url, params, timeout = s.calls[0]
    assert url == "http://g/json"
    assert params == {"address": "1 Main,LA,CA", "key": "gk"}
    assert timeout == 10.0


def test_zero_results():
    with pytest.raises(GeocodeError):
        geocode("a", "b", "c", S, Session(Resp({"status": "ZERO_RESULTS", "results": []})))


def test_network_and_json_errors():
    with pytest.raises(GeocodeError):
        geocode("a", "b", "c", S, Session(exc=requests.Timeout()))
    with pytest.raises(GeocodeError):
        geocode("a", "b", "c", S, Session(Resp(bad_json=True)))
