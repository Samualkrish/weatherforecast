# rust-crate-contracts assumptions
- `cargo`/`rustc` are not installed in this sandbox, so `cargo build`/`cargo test` could not be run and
  `rust/Cargo.lock` could NOT be generated. Run `cd rust && cargo generate-lockfile` (or `cargo build`) and commit it.
- Crate also has a lib target named `weather_api` (package `weather-api`) so integration tests can `use weather_api::...`.
- `GeocodeError`/`UpstreamError` variants (Network, Status(u16), InvalidJson, NotOk(String), NoLocation) are my choice; messages carry no URL/key.
- `HTTP_TIMEOUT_S` is trimmed before parsing; NaN/inf are treated as invalid.
- `rust/src/geocode.rs`, `forecast.rs`, `app.rs` hold only a placeholder comment; later tasks fill them in.
