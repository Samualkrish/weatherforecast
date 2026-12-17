# weatherforecast

Real Time Weather Information using a Forecast.io-compatible API.

The app is a static-looking weather page served by PHP, backed by a Python (Flask) service that geocodes an
address with Google and fetches the forecast from a Forecast.io-compatible API (default: Pirate Weather).

## Layout

| Path | What it is |
|------|-----------|
| `php/` | Web tier. `public/index.php` serves the page, `public/assets/homework8.{js,css}` is its front end, `public/forecast.php` proxies to the Python service through `src/ForecastProxy.php`. Tests in `tests/`. |
| `rust/` | Rust `weather-api` service (axum, tokio, reqwest). Implements the same `GET /api/forecast` contract. Deployed as the compose `api` service. Tests run with `cargo test`. |
| `python/` | Reference implementation: Python package `weather_api` (Flask). `GET /api/forecast` geocodes the address (`geocode.py`) and fetches the forecast (`forecast.py`). Config in `config.py`. Tests in `tests/`. Kept in the tree but no longer deployed. |
| `docker-compose.yml` | Runs `api` (the Rust service built from `./rust`, internal only) and `web` (PHP, published on port 8080). |
| `ServerFile/` | Restored legacy standalone endpoint `forecast.php` (geocodes with Google, then fetches the forecast directly). Keys come from `GOOGLE_GEOCODE_KEY` and `FORECAST_API_KEY`, the base URL from `FORECAST_API_BASE` (default `https://api.pirateweather.net/forecast`). Not used by the page and not part of `docker-compose.yml`; the app uses `php/public/forecast.php`. |
| `.env.example` | Template for the environment file. |

### HTTP contract

`GET /api/forecast?street=S&city=C&state=ST&degree=F|C`

- `200`: the upstream forecast JSON, unchanged (Forecast.io format).
- `404`: a field is missing or empty, or geocoding failed.
- `502`: the forecast service is unavailable.

`degree=C` requests SI units; any other value requests US units.

## Run with Docker

1. Copy the template and fill in the keys:

   ```sh
   cp .env.example .env
   ```

   Set `GOOGLE_GEOCODE_KEY` and `FORECAST_API_KEY`. `FB_APP_ID` is optional.
   The `api` image is built from `./rust` (the Rust service); `python/` is no longer deployed.
2. Start both services:

   ```sh
   docker compose up
   ```

3. Open <http://localhost:8080/>.

The `.env` file is git-ignored. Keys come only from the environment.

## Run the Rust service locally

```sh
cd rust
cargo run                      # listens on 0.0.0.0:5000
```

It reads the same environment variables as `.env.example` (`GOOGLE_GEOCODE_KEY`, `FORECAST_API_KEY`,
`FORECAST_API_BASE`, `GEOCODE_API_BASE`, `HTTP_TIMEOUT_S`).

## Run the Python service locally

```sh
cd python
pip install -e '.[dev]'
python -m weather_api          # dev server on PORT (default 5000)
```

## Tests

```sh
cd rust && cargo test
cd python && pip install -e '.[dev]' && pytest
php php/tests/ForecastProxyTest.php
```

## Environment variables

| Variable | Used by | Default | Purpose |
|----------|---------|---------|---------|
| `GOOGLE_GEOCODE_KEY` | python (also `ServerFile/forecast.php`) | none (required) | Google Geocoding API key. |
| `FORECAST_API_KEY` | python (also `ServerFile/forecast.php`) | none (required) | Forecast.io-compatible API key. |
| `FORECAST_API_BASE` | python (also `ServerFile/forecast.php`) | `https://api.pirateweather.net/forecast` | Base URL of the forecast API. Change it to switch providers. |
| `GEOCODE_API_BASE` | python | Google Geocoding endpoint | Base URL of the geocoding API. |
| `HTTP_TIMEOUT_S` | python, rust | `10` | Timeout in seconds for upstream HTTP calls. Rust: an invalid or non-positive value falls back to `10` with a warning on stderr (Python exits instead). |
| `PORT` | python | `5000` | Port for `python -m weather_api`. |
| `FB_APP_ID` | php (and page) | empty | Facebook app ID read by the page. Optional. |
| `WEATHER_API_URL` | php | `http://api:5000` | Where `forecast.php` sends requests (the `api` service: Rust in compose). |

## Security

**API keys were committed in earlier git history.** The keys were hard-coded in the original `ServerFile/` files.
The restored `ServerFile/forecast.php` reads them from the environment instead and holds no secrets. Deleting the
old files does not remove the keys from git history, and the keys may already be public. Serving `ServerFile/`
publicly exposes an open CORS proxy that spends your API quota.

The owner must:

1. Rotate the Google Geocoding key and the Forecast.io key at the provider.
2. Put the new values only in the git-ignored `.env` file.

History was not rewritten and no force-push was made. Rewriting history would not help without rotating the keys.
