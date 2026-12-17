# Assumptions: Rust port (docs)

- `python/` is kept in the tree as the reference implementation and is not deleted. It is no longer deployed by
  `docker-compose.yml`, which builds `api` from `./rust`. Removing it is a follow-up.
- The PHP web tier (`php/`) and the browser JavaScript are unchanged by design. Only the `api` service moved to Rust;
  `web` still proxies to `WEATHER_API_URL=http://api:5000`.
- `HTTP_TIMEOUT_S` deviation: Rust falls back to `10` on an invalid or non-positive value, Python exits.
