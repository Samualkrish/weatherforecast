# syntax=docker/dockerfile:1
FROM rust:1-slim AS build
WORKDIR /app
# Cache dependencies: build them against stub sources before copying the real ones.
COPY Cargo.toml Cargo.lock ./
RUN mkdir src \
 && echo "" > src/lib.rs \
 && echo "fn main() {}" > src/main.rs \
 && cargo build --release --locked \
 && rm -rf src
COPY src/ ./src/
RUN touch src/lib.rs src/main.rs \
 && cargo build --release --locked \
 && install -m 0755 target/release/weather-api /usr/local/bin/weather-api

FROM debian:bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --system --no-create-home --uid 10001 appuser
COPY --from=build /usr/local/bin/weather-api /usr/local/bin/weather-api
USER appuser
EXPOSE 5000
CMD ["weather-api"]
