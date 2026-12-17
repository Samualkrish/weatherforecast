//! HTTP layer: `GET /api/forecast`, the same contract as `python/weather_api/app.py`.
use crate::config::Settings;
use crate::forecast::fetch_forecast;
use crate::geocode::geocode;
use axum::body::Body;
use axum::extract::{RawQuery, State};
use axum::http::{header, StatusCode};
use axum::response::{IntoResponse, Response};
use axum::routing::get;
use axum::Router;
use serde::Serialize;
use std::sync::Arc;
use std::time::Duration;

const FIELDS: [&str; 4] = ["street", "city", "state", "degree"];

#[derive(Clone)]
struct AppState {
    settings: Arc<Settings>,
    client: reqwest::Client,
}

/// Field order matters: it is the JSON key order of the response.
#[derive(Serialize)]
struct MissingFields {
    #[serde(rename = "errorCode")]
    error_code: &'static str,
    #[serde(rename = "errorMessage")]
    error_message: &'static str,
    fields: &'static str,
}

#[derive(Serialize)]
struct Unavailable {
    #[serde(rename = "errorCode")]
    error_code: &'static str,
    #[serde(rename = "errorMessage")]
    error_message: &'static str,
}

fn json_bytes(status: StatusCode, body: impl Into<Body>) -> Response {
    let headers = [(header::CONTENT_TYPE, "application/json")];
    (status, headers, body.into()).into_response()
}

fn json_response<T: Serialize>(status: StatusCode, body: &T) -> Response {
    match serde_json::to_vec(body) {
        Ok(bytes) => json_bytes(status, bytes),
        Err(_) => StatusCode::INTERNAL_SERVER_ERROR.into_response(),
    }
}

fn missing_fields_response() -> Response {
    json_response(
        StatusCode::NOT_FOUND,
        &MissingFields {
            error_code: "404",
            error_message: "The necessary fields are missing",
            fields: "address and degree needed",
        },
    )
}

fn unavailable_response() -> Response {
    json_response(
        StatusCode::BAD_GATEWAY,
        &Unavailable {
            error_code: "502",
            error_message: "Weather service unavailable",
        },
    )
}

/// First occurrence of each field, url-decoded and trimmed; `None` if any is missing or empty.
fn parse_fields(raw: Option<&str>) -> Option<[String; 4]> {
    let raw = raw.unwrap_or("");
    let mut values: [Option<String>; 4] = [None, None, None, None];
    for (key, value) in url::form_urlencoded::parse(raw.as_bytes()) {
        if let Some(i) = FIELDS.iter().position(|f| *f == key) {
            if values[i].is_none() {
                values[i] = Some(value.trim().to_string());
            }
        }
    }
    let [Some(street), Some(city), Some(state), Some(degree)] = values else {
        return None;
    };
    let all = [street, city, state, degree];
    if all.iter().any(|v| v.is_empty()) {
        return None;
    }
    Some(all)
}

async fn forecast(State(state): State<AppState>, RawQuery(raw): RawQuery) -> Response {
    let Some([street, city, region, degree]) = parse_fields(raw.as_deref()) else {
        return missing_fields_response();
    };
    let located = geocode(&street, &city, &region, &state.settings, &state.client).await;
    let Ok((lat, lng)) = located else {
        return missing_fields_response();
    };
    match fetch_forecast(lat, lng, &degree, &state.settings, &state.client).await {
        Ok(body) => json_bytes(StatusCode::OK, body),
        Err(_) => unavailable_response(),
    }
}

/// One shared client whose timeout is `settings.timeout_s` seconds.
pub fn build_client(settings: &Settings) -> reqwest::Client {
    reqwest::Client::builder()
        .timeout(Duration::from_secs_f64(settings.timeout_s))
        .build()
        .unwrap_or_default()
}

pub fn router(settings: Settings, client: reqwest::Client) -> Router {
    Router::new()
        .route("/api/forecast", get(forecast))
        .with_state(AppState {
            settings: Arc::new(settings),
            client,
        })
}
