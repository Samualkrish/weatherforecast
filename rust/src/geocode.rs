//! Google-compatible geocoding client. Errors never carry the URL, key or reqwest text.
use crate::config::Settings;
use crate::error::GeocodeError;

/// Resolve `street,city,state` to `(lat, lng)`.
pub async fn geocode(
    street: &str,
    city: &str,
    state: &str,
    settings: &Settings,
    client: &reqwest::Client,
) -> Result<(f64, f64), GeocodeError> {
    let address = format!("{street},{city},{state}");
    let response = client
        .get(&settings.geocode_api_base)
        .query(&[
            ("address", address.as_str()),
            ("key", settings.google_geocode_key.as_str()),
        ])
        .send()
        .await
        .map_err(|_| GeocodeError::Network)?;
    let status = response.status();
    if !status.is_success() {
        return Err(GeocodeError::Status(status.as_u16()));
    }
    let body = response.bytes().await.map_err(|_| GeocodeError::Network)?;
    let json: serde_json::Value =
        serde_json::from_slice(&body).map_err(|_| GeocodeError::InvalidJson)?;
    parse_location(&json)
}

fn parse_location(json: &serde_json::Value) -> Result<(f64, f64), GeocodeError> {
    let status = json.get("status").and_then(|s| s.as_str()).unwrap_or("");
    if status != "OK" {
        return Err(GeocodeError::NotOk(status.to_string()));
    }
    let location = json
        .pointer("/results/0/geometry/location")
        .ok_or(GeocodeError::NoLocation)?;
    let lat = location.get("lat").and_then(|v| v.as_f64());
    let lng = location.get("lng").and_then(|v| v.as_f64());
    match (lat, lng) {
        (Some(lat), Some(lng)) => Ok((lat, lng)),
        _ => Err(GeocodeError::NoLocation),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn parses_location() {
        let v = json!({"status":"OK","results":[{"geometry":{"location":{"lat":1.5,"lng":-2.0}}}]});
        assert_eq!(parse_location(&v).unwrap(), (1.5, -2.0));
    }

    #[test]
    fn rejects_bad_status_and_missing_location() {
        assert!(matches!(
            parse_location(&json!({"status":"ZERO_RESULTS","results":[]})),
            Err(GeocodeError::NotOk(_))
        ));
        assert!(matches!(
            parse_location(&json!({"status":"OK","results":[]})),
            Err(GeocodeError::NoLocation)
        ));
        let v = json!({"status":"OK","results":[{"geometry":{"location":{"lat":"x","lng":1}}}]});
        assert!(matches!(parse_location(&v), Err(GeocodeError::NoLocation)));
    }
}
