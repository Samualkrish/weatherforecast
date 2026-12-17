# rust-http-app assumptions
- Query parsing uses `url::form_urlencoded` (already a dependency): `+` decodes to a space, first occurrence wins, values are trimmed.
- If the shared client cannot be built, `build_client` falls back to a default client (no timeout) rather than panicking; this only happens when TLS backend init fails.
- An unserialisable body would return 500; unreachable for the fixed structs.
- The worker sandbox had no Rust toolchain (cargo not found), so fmt/clippy/test were NOT run here; the code was reviewed by hand. The verifier must run: cd rust && cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test.
