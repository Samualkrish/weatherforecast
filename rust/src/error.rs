//! Error types. Invariant: messages never contain URLs, API keys or reqwest error text,
//! because upstream URLs carry the keys.
use thiserror::Error;

/// Geocoding failed; the HTTP layer maps every variant to the same 404 body.
#[derive(Debug, Error)]
pub enum GeocodeError {
    #[error("geocoding request failed")]
    Network,
    #[error("geocoding service returned HTTP status {0}")]
    Status(u16),
    #[error("geocoding response was not valid JSON")]
    InvalidJson,
    #[error("geocoding returned status {0}")]
    NotOk(String),
    #[error("geocoding response had no coordinates")]
    NoLocation,
}

/// The forecast upstream failed; the HTTP layer maps every variant to the same 502 body.
#[derive(Debug, Error)]
pub enum UpstreamError {
    #[error("forecast request failed")]
    Network,
    #[error("forecast service returned HTTP status {0}")]
    Status(u16),
    #[error("forecast response was not valid JSON")]
    InvalidJson,
}
