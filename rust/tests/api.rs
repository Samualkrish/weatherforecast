use axum::body::Body;
use axum::extract::{Query, State};
use axum::http::{header, Request, StatusCode};
use axum::response::IntoResponse;
use axum::routing::get;
use axum::Router;
use http_body_util::BodyExt;
use std::collections::HashMap;
use std::sync::{Arc, Mutex};
use tower::ServiceExt;
use weather_api::app::{build_client, router};
use weather_api::config::Settings;

const KEY: &str = "SECRET-FORECAST-KEY";
const MISSING: &str = r#"{"errorCode":"404","errorMessage":"The necessary fields are missing","fields":"address and degree needed"}"#;
const UNAVAILABLE: &str = r#"{"errorCode":"502","errorMessage":"Weather service unavailable"}"#;
const OK_GEOCODE: &str =
    r#"{"status":"OK","results":[{"geometry":{"location":{"lat":40.0,"lng":-74.5}}}]}"#;
// Deliberately not key-sorted, with odd spacing, to prove byte passthrough.
const FORECAST_BODY: &str =
    r#"{"timezone": "America/New_York",  "currently":{"temperature":71.5},"alerts":[]}"#;

type Seen = Arc<Mutex<Vec<(String, HashMap<String, String>)>>>;

#[derive(Clone)]
struct Stub {
    geocode_body: &'static str,
    forecast_status: StatusCode,
    forecast_body: &'static str,
    seen: Seen,
}

impl Stub {
    fn ok() -> Self {
        Stub {
            geocode_body: OK_GEOCODE,
            forecast_status: StatusCode::OK,
            forecast_body: FORECAST_BODY,
            seen: Arc::default(),
        }
    }
}

async fn geocode_handler(State(s): State<Stub>) -> impl IntoResponse {
    ([(header::CONTENT_TYPE, "application/json")], s.geocode_body)
}

async fn forecast_handler(
    State(s): State<Stub>,
    uri: axum::http::Uri,
    Query(q): Query<HashMap<String, String>>,
) -> impl IntoResponse {
    s.seen.lock().unwrap().push((uri.path().to_string(), q));
    (s.forecast_status, s.forecast_body)
}

async fn start(stub: Stub) -> String {
    let app = Router::new()
        .route("/geocode", get(geocode_handler))
        .route("/forecast/*rest", get(forecast_handler))
        .with_state(stub);
    let listener = tokio::net::TcpListener::bind("127.0.0.1:0").await.unwrap();
    let addr = listener.local_addr().unwrap();
    tokio::spawn(async move {
        axum::serve(listener, app).await.unwrap();
    });
    format!("http://{addr}")
}

fn settings(base: &str) -> Settings {
    Settings {
        google_geocode_key: "GKEY".into(),
        forecast_api_key: KEY.into(),
        forecast_api_base: format!("{base}/forecast"),
        geocode_api_base: format!("{base}/geocode"),
        timeout_s: 5.0,
    }
}

async fn call(settings: Settings, query: &str) -> (StatusCode, Option<String>, Vec<u8>) {
    let client = build_client(&settings);
    let response = router(settings, client)
        .oneshot(
            Request::builder()
                .uri(format!("/api/forecast?{query}"))
                .body(Body::empty())
                .unwrap(),
        )
        .await
        .unwrap();
    let status = response.status();
    let ct = response
        .headers()
        .get(header::CONTENT_TYPE)
        .map(|v| v.to_str().unwrap().to_string());
    let body = response.into_body().collect().await.unwrap().to_bytes();
    (status, ct, body.to_vec())
}

const FULL: &str = "street=1+Main+St&city=Newark&state=NJ&degree=F";

#[tokio::test]
async fn passthrough_returns_upstream_bytes() {
    let base = start(Stub::ok()).await;
    let (status, ct, body) = call(settings(&base), FULL).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(ct.as_deref(), Some("application/json"));
    assert_eq!(body, FORECAST_BODY.as_bytes());
}

#[tokio::test]
async fn missing_field_gives_404() {
    let base = start(Stub::ok()).await;
    let (status, ct, body) = call(settings(&base), "street=x&city=y&state=NJ").await;
    assert_eq!(status, StatusCode::NOT_FOUND);
    assert_eq!(ct.as_deref(), Some("application/json"));
    assert_eq!(body, MISSING.as_bytes());
}

#[tokio::test]
async fn blank_field_gives_404() {
    let base = start(Stub::ok()).await;
    let query = "street=x&city=%20%20&state=NJ&degree=F";
    let (status, _, body) = call(settings(&base), query).await;
    assert_eq!(status, StatusCode::NOT_FOUND);
    assert_eq!(body, MISSING.as_bytes());
}

#[tokio::test]
async fn geocode_zero_results_gives_404() {
    let mut stub = Stub::ok();
    stub.geocode_body = r#"{"status":"ZERO_RESULTS","results":[]}"#;
    let base = start(stub).await;
    let (status, _, body) = call(settings(&base), FULL).await;
    assert_eq!(status, StatusCode::NOT_FOUND);
    assert_eq!(body, MISSING.as_bytes());
}

#[tokio::test]
async fn geocode_network_error_gives_404() {
    let base = start(Stub::ok()).await;
    let closed = {
        let l = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        format!("http://{}", l.local_addr().unwrap())
    };
    let mut s = settings(&base);
    s.geocode_api_base = format!("{closed}/geocode");
    let (status, _, body) = call(s, FULL).await;
    assert_eq!(status, StatusCode::NOT_FOUND);
    assert_eq!(body, MISSING.as_bytes());
}

#[tokio::test]
async fn forecast_http_error_gives_502_without_key() {
    let mut stub = Stub::ok();
    stub.forecast_status = StatusCode::INTERNAL_SERVER_ERROR;
    let base = start(stub).await;
    let (status, ct, body) = call(settings(&base), FULL).await;
    assert_eq!(status, StatusCode::BAD_GATEWAY);
    assert_eq!(ct.as_deref(), Some("application/json"));
    assert_eq!(body, UNAVAILABLE.as_bytes());
    assert!(!String::from_utf8(body).unwrap().contains(KEY));
}

#[tokio::test]
async fn forecast_invalid_json_gives_502() {
    let mut stub = Stub::ok();
    stub.forecast_body = "not json";
    let base = start(stub).await;
    let (status, _, body) = call(settings(&base), FULL).await;
    assert_eq!(status, StatusCode::BAD_GATEWAY);
    assert_eq!(body, UNAVAILABLE.as_bytes());
}

#[tokio::test]
async fn celsius_sends_si_units_and_exclude_flags() {
    let stub = Stub::ok();
    let seen = stub.seen.clone();
    let base = start(stub).await;
    let (status, _, _) = call(settings(&base), "street=a&city=b&state=NJ&degree=C").await;
    assert_eq!(status, StatusCode::OK);
    let seen = seen.lock().unwrap();
    assert_eq!(seen.len(), 1);
    assert_eq!(seen[0].0, format!("/forecast/{KEY}/40.0,-74.5"));
    assert_eq!(seen[0].1.get("units").map(String::as_str), Some("si"));
    assert_eq!(seen[0].1.get("exclude").map(String::as_str), Some("flags"));
}
