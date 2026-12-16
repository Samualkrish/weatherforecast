# Assumptions: py-config-env

- `DEFAULT_FORECAST_API_BASE` is now `https://api.pirateweather.net/forecast` (was `https://api.pirateweather.net`). `load_config()` uses the same constant, so it gets the new default too.
- `Settings.from_env()` now defaults `FORECAST_API_BASE` to the Pirate Weather URL, not the legacy Forecast.io URL. The spec's test requires this. The `Settings` dataclass field default (`LEGACY_FORECAST_API_BASE`) is unchanged, as the spec asked.
- `Settings.from_env()` reads `HTTP_TIMEOUT_S` as a float with default 10.0.
- `load_config()` and its `DEFAULT_TIMEOUT_S = 15.0` are left unchanged. Nothing in the spec covers them.
- Verification: `pytest tests/test_config.py` passes (2 tests). `test_forecast.py` and `test_geocode.py` could not be collected in this sandbox because `requests` is not installed and there is no network to install it. They do not depend on the changed defaults (they build `Settings` directly), but this was not observed.
