import requests

from weather_api.app import create_app
from weather_api.config import Settings

S = Settings(
    google_geocode_key="gk",
    forecast_api_key="fk",
    forecast_api_base="http://f/forecast",
    geocode_api_base="http://g/json",
)
GEO_OK = {"status": "OK", "results": [{"geometry": {"location": {"lat": 34.0, "lng": -118.0}}}]}
PAYLOAD = {"currently": {"summary": "Clear"}, "hourly": {"data": []}, "daily": {"data": []}}
QUERY = {"street": "1 Main", "city": "LA", "state": "CA", "degree": "F"}
MISSING = {
    "errorCode": "404",
    "errorMessage": "The necessary fields are missing",
    "fields": "address and degree needed",
}


class Resp:
    def __init__(self, data=None, status=200):
        self.data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError("boom secret-key")

    def json(self):
        return self.data


class Session:
    def __init__(self, geo=None, forecast=None):
        self.geo, self.forecast, self.calls = geo or Resp(GEO_OK), forecast or Resp(PAYLOAD), []

    def get(self, url, params=None, timeout=None):
        self.calls.append((url, params, timeout))
        return self.geo if url == "http://g/json" else self.forecast


def client(session):
    return create_app(S, session).test_client()


def test_success_passthrough():
    s = Session()
    r = client(s).get("/api/forecast", query_string=QUERY)
    assert r.status_code == 200
    assert r.is_json
    assert r.get_json() == PAYLOAD


def test_missing_or_blank_field_404():
    s = Session()
    c = client(s)
    for name in QUERY:
        q = {k: v for k, v in QUERY.items() if k != name}
        r = c.get("/api/forecast", query_string=q)
        assert r.status_code == 404
        assert r.get_json() == MISSING
    r = c.get("/api/forecast", query_string={**QUERY, "city": "   "})
    assert r.status_code == 404
    assert s.calls == []


def test_geocode_zero_results_404():
    s = Session(geo=Resp({"status": "ZERO_RESULTS", "results": []}))
    r = client(s).get("/api/forecast", query_string=QUERY)
    assert r.status_code == 404
    assert r.get_json() == MISSING


def test_upstream_http_error_502():
    s = Session(forecast=Resp(status=500))
    r = client(s).get("/api/forecast", query_string=QUERY)
    assert r.status_code == 502
    assert r.get_json() == {"errorCode": "502", "errorMessage": "Weather service unavailable"}
    assert "secret" not in r.get_data(as_text=True)


def test_degree_c_sends_si_units():
    s = Session()
    client(s).get("/api/forecast", query_string={**QUERY, "degree": "C"})
    url, params, _ = s.calls[-1]
    assert url.startswith("http://f/forecast/fk/")
    assert params["units"] == "si"
