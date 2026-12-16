from weather_api.config import DEFAULT_FORECAST_API_BASE, Settings

_ENV_NAMES = ("GOOGLE_GEOCODE_KEY", "FORECAST_API_KEY", "FORECAST_API_BASE", "GEOCODE_API_BASE", "HTTP_TIMEOUT_S")


def _clear_env(monkeypatch):
    for name in _ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_defaults_when_no_env(monkeypatch):
    _clear_env(monkeypatch)
    s = Settings.from_env()
    assert s.forecast_api_base == "https://api.pirateweather.net/forecast"
    assert s.forecast_api_base == DEFAULT_FORECAST_API_BASE
    assert s.timeout_s == 10.0


def test_reads_env_names(monkeypatch):
    _clear_env(monkeypatch)
    monkeypatch.setenv("GOOGLE_GEOCODE_KEY", "gk")
    monkeypatch.setenv("FORECAST_API_KEY", "fk")
    monkeypatch.setenv("HTTP_TIMEOUT_S", "3.5")
    monkeypatch.setenv("FORECAST_API_BASE", "http://x")
    s = Settings.from_env()
    assert s.google_geocode_key == "gk"
    assert s.forecast_api_key == "fk"
    assert s.timeout_s == 3.5
    assert s.forecast_api_base == "http://x"
