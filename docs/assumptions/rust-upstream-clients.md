# rust-upstream-clients assumptions
- `cargo` is not installed in the worker sandbox, so `cargo test` / `cargo clippy` / `cargo fmt` were NOT run for
  rust/src/geocode.rs and rust/src/forecast.rs. The code was written to compile against the existing `Settings`
  and `error.rs` types; the factory gate must confirm.
- `GeocodeError::NotOk` carries the provider's `status` string (e.g. ZERO_RESULTS), never a URL or key.
- Geocode and forecast response bodies are read as bytes and parsed with `serde_json::from_slice`; a body-read failure is `Network`.
- Parsing is split into the private `parse_location` so it can be unit tested without network.
