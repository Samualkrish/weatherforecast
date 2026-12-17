//! Forecast.io-compatible client. Errors never carry the URL, key or reqwest text.
use crate::config::Settings;
use crate::error::UpstreamError;
use bytes::Bytes;

/// `"si"` only for degree `"C"`, otherwise `"us"`.
pub fn units_for(degree: &str) -> &'static str {
    if degree == "C" {
        "si"
    } else {
        "us"
    }
}

/// `{base}/{key}/{lat},{lng}`; `{:?}` keeps `40.0` like Python's repr.
pub fn forecast_url(lat: f64, lng: f64, settings: &Settings) -> String {
    format!(
        "{}/{}/{:?},{:?}",
        settings.forecast_api_base.trim_end_matches('/'),
        settings.forecast_api_key,
        lat,
        lng
    )
}

/// Fetch the forecast; returns the upstream body unchanged once it parses as JSON.
pub async fn fetch_forecast(
    lat: f64,
    lng: f64,
    degree: &str,
    settings: &Settings,
    client: &reqwest::Client,
) -> Result<Bytes, UpstreamError> {
    let response = client
        .get(forecast_url(lat, lng, settings))
        .query(&[("units", units_for(degree)), ("exclude", "flags")])
        .send()
        .await
        .map_err(|_| UpstreamError::Network)?;
    let status = response.status();
    if !status.is_success() {
        return Err(UpstreamError::Status(status.as_u16()));
    }
    let body = response.bytes().await.map_err(|_| UpstreamError::Network)?;
    serde_json::from_slice::<serde_json::Value>(&body).map_err(|_| UpstreamError::InvalidJson)?;
    Ok(body)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn settings(base: &str) -> Settings {
        Settings {
            google_geocode_key: String::new(),
            forecast_api_key: "KEY".into(),
            forecast_api_base: base.into(),
            geocode_api_base: String::new(),
            timeout_s: 10.0,
        }
    }

    #[test]
    fn units() {
        assert_eq!(units_for("C"), "si");
        assert_eq!(units_for("F"), "us");
        assert_eq!(units_for("c"), "us");
    }

    #[test]
    fn url_format() {
        assert_eq!(
            forecast_url(40.0, -74.5, &settings("http://h/forecast/")),
            "http://h/forecast/KEY/40.0,-74.5"
        );
    }
}
