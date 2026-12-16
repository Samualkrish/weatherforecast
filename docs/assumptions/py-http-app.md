# py-http-app assumptions

- Flask JSON key sorting is disabled (`app.json.sort_keys = False`) so the upstream dict is passed through in its original order.
- Geocode failures and missing fields share one 404 body, as in the legacy `forecast.php`.
- No exception text or keys reach responses; only fixed bodies are returned.
- `pytest` could not be run in this sandbox: Flask and requests are not installed and there is no network (pip cannot reach PyPI). Only `py_compile` was run on the new files. The tests need `pip install -e 'python[dev]'` first.
- `config.py` still defaults to the legacy Forecast.io base; that belongs to task `py-config-env`.
