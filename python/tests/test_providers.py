"""Tests for weather_api.config and weather_api.providers (no network)."""
from __future__ import annotations

import json
import socket
import unittest
import urllib.error
import urllib.parse
from unittest import mock

from weather_api import providers
from weather_api.config import Config, load_config
from weather_api.providers import UpstreamError, fetch_forecast, geocode

GKEY = "GOOGLEKEY123"
FKEY = "FORECASTKEY456"


def make_cfg(**over) -> Config:
    base = dict(
        google_api_key=GKEY,
        forecast_api_key=FKEY,
        forecast_api_base="https://api.pirateweather.net",
        timeout_s=7.5,
    )
    base.update(over)
    return Config(**base)


class FakeResp:
    def __init__(self, body, status=200):
        self._body = body.encode("utf-8") if isinstance(body, str) else body
        self.status = status

    def read(self):
        return self._body

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def patch_urlopen(**kw):
    return mock.patch("urllib.request.urlopen", **kw)


class LoadConfigTest(unittest.TestCase):
    def test_defaults(self):
        cfg = load_config({})
        self.assertEqual(cfg, Config("", "", "https://api.pirateweather.net", 15.0))

    def test_values_and_trailing_slash(self):
        cfg = load_config({
            "GOOGLE_GEOCODING_API_KEY": "g",
            "FORECAST_API_KEY": "f",
            "FORECAST_API_BASE": "http://stub:9000/",
            "HTTP_TIMEOUT_S": "3",
        })
        self.assertEqual(cfg, Config("g", "f", "http://stub:9000", 3.0))

    def test_reads_os_environ_by_default(self):
        with mock.patch.dict("os.environ", {"FORECAST_API_KEY": "envkey"}, clear=True):
            self.assertEqual(load_config().forecast_api_key, "envkey")

    def test_frozen(self):
        cfg = load_config({})
        with self.assertRaises(Exception):
            cfg.timeout_s = 1  # type: ignore[misc]


class GeocodeTest(unittest.TestCase):
    OK = json.dumps({"status": "OK", "results": [
        {"geometry": {"location": {"lat": 34.05, "lng": -118.24}}}]})

    def test_ok_returns_floats_and_timeout(self):
        with patch_urlopen(return_value=FakeResp(self.OK)) as m:
            self.assertEqual(geocode("1 Main St,LA,CA", make_cfg()), (34.05, -118.24))
        url = m.call_args.args[0]
        self.assertTrue(url.startswith("https://maps.googleapis.com/maps/api/geocode/json?"))
        self.assertEqual(m.call_args.kwargs.get("timeout"), 7.5)

    def test_address_with_spaces_and_ampersand_is_encoded(self):
        address = "3rd & Main St,Los Angeles,CA"
        with patch_urlopen(return_value=FakeResp(self.OK)) as m:
            geocode(address, make_cfg())
        url = m.call_args.args[0]
        query = url.split("?", 1)[1]
        self.assertNotIn(" ", url)
        self.assertNotIn("& ", url)
        params = urllib.parse.parse_qs(query)
        self.assertEqual(params, {"address": [address], "key": [GKEY]})

    def test_zero_results_returns_none(self):
        body = json.dumps({"status": "ZERO_RESULTS", "results": []})
        with patch_urlopen(return_value=FakeResp(body)):
            self.assertIsNone(geocode("nowhere", make_cfg()))

    def test_ok_without_results_returns_none(self):
        body = json.dumps({"status": "OK", "results": []})
        with patch_urlopen(return_value=FakeResp(body)):
            self.assertIsNone(geocode("nowhere", make_cfg()))

    def test_other_status_raises(self):
        body = json.dumps({"status": "REQUEST_DENIED", "results": []})
        with patch_urlopen(return_value=FakeResp(body)):
            with self.assertRaises(UpstreamError):
                geocode("x", make_cfg())

    def test_missing_key_raises_without_call(self):
        with patch_urlopen() as m:
            with self.assertRaises(UpstreamError):
                geocode("x", make_cfg(google_api_key=""))
        m.assert_not_called()

    def test_network_error_raises(self):
        with patch_urlopen(side_effect=urllib.error.URLError("down")):
            with self.assertRaises(UpstreamError):
                geocode("x", make_cfg())

    def test_timeout_raises(self):
        with patch_urlopen(side_effect=socket.timeout("slow")):
            with self.assertRaises(UpstreamError):
                geocode("x", make_cfg())

    def test_bad_json_raises(self):
        with patch_urlopen(return_value=FakeResp("<html>")):
            with self.assertRaises(UpstreamError):
                geocode("x", make_cfg())

    def test_error_message_does_not_leak_key(self):
        with patch_urlopen(side_effect=urllib.error.HTTPError(
                "https://x/?key=" + GKEY, 500, "err", {}, None)):
            with self.assertRaises(UpstreamError) as ctx:
                geocode("x", make_cfg())
        self.assertNotIn(GKEY, str(ctx.exception))


class FetchForecastTest(unittest.TestCase):
    BODY = '{"latitude": 34.05, "longitude": -118.24, "timezone": "America/Los_Angeles",  "currently": {}}'

    def test_url_shape_lat_first_and_body_unchanged(self):
        with patch_urlopen(return_value=FakeResp(self.BODY)) as m:
            out = fetch_forecast(34.05, -118.24, "si", make_cfg())
        self.assertEqual(out, self.BODY)
        self.assertEqual(
            m.call_args.args[0],
            f"https://api.pirateweather.net/forecast/{FKEY}/34.05,-118.24?units=si&exclude=flags",
        )
        self.assertEqual(m.call_args.kwargs.get("timeout"), 7.5)

    def test_us_units_and_custom_base(self):
        with patch_urlopen(return_value=FakeResp(self.BODY)) as m:
            fetch_forecast(1.5, 2.5, "us", make_cfg(forecast_api_base="http://stub:9000"))
        self.assertEqual(
            m.call_args.args[0], f"http://stub:9000/forecast/{FKEY}/1.5,2.5?units=us&exclude=flags")

    def test_invalid_units_raise_value_error(self):
        with patch_urlopen() as m:
            with self.assertRaises(ValueError):
                fetch_forecast(1, 2, "metric", make_cfg())
        m.assert_not_called()

    def test_missing_key_raises(self):
        with patch_urlopen() as m:
            with self.assertRaises(UpstreamError):
                fetch_forecast(1, 2, "us", make_cfg(forecast_api_key=""))
        m.assert_not_called()

    def test_http_error_raises(self):
        with patch_urlopen(side_effect=urllib.error.HTTPError("u", 503, "x", {}, None)):
            with self.assertRaises(UpstreamError):
                fetch_forecast(1, 2, "us", make_cfg())

    def test_non_2xx_status_raises(self):
        with patch_urlopen(return_value=FakeResp(self.BODY, status=301)):
            with self.assertRaises(UpstreamError):
                fetch_forecast(1, 2, "us", make_cfg())

    def test_network_error_raises(self):
        with patch_urlopen(side_effect=urllib.error.URLError("down")):
            with self.assertRaises(UpstreamError):
                fetch_forecast(1, 2, "us", make_cfg())

    def test_timeout_raises(self):
        with patch_urlopen(side_effect=TimeoutError()):
            with self.assertRaises(UpstreamError):
                fetch_forecast(1, 2, "us", make_cfg())

    def test_non_json_body_raises(self):
        with patch_urlopen(return_value=FakeResp("Service Unavailable")):
            with self.assertRaises(UpstreamError) as ctx:
                fetch_forecast(1, 2, "us", make_cfg())
        self.assertNotIn(FKEY, str(ctx.exception))

    def test_module_exports(self):
        self.assertTrue(issubclass(providers.UpstreamError, Exception))


if __name__ == "__main__":
    unittest.main()
