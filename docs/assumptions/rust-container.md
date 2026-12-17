# rust-container assumptions

- Docker is not installed in the sandbox, so `docker build rust/` and `docker compose config` were NOT run.
  The compose diff is a single line (`api.build.context: ./rust`); YAML structure is otherwise unchanged.
- `rust/Cargo.lock` did not exist when this task ran (another task owns Cargo.toml/lock). The Dockerfile
  copies it and builds with `--locked`, so the build fails until Cargo.lock is committed.
- Dependency caching builds against stub `src/lib.rs` and `src/main.rs` (the crate has both a lib and a bin).
- `.dockerignore` also excludes `.git` and `.env` so secrets never enter the build context.
