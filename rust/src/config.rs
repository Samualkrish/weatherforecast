//! Runtime configuration read from the environment (same names as the Python `Settings`).

pub const DEFAULT_FORECAST_API_BASE: &str = "https://api.pirateweather.net/forecast";
pub const DEFAULT_GEOCODE_API_BASE: &str = "https://maps.googleapis.com/maps/api/geocode/json";
pub const DEFAULT_TIMEOUT_S: f64 = 10.0;

/// Invariants: `forecast_api_base` has no trailing '/'; `timeout_s` is finite and > 0.
#[derive(Clone, Debug)]
pub struct Settings {
    pub google_geocode_key: String,
    pub forecast_api_key: String,
    pub forecast_api_base: String,
    pub geocode_api_base: String,
    pub timeout_s: f64,
}

impl Settings {
    pub fn from_env() -> Self {
        Self::from_map(|k| std::env::var(k).ok())
    }

    /// Testable core of `from_env`. An empty value means "use the default".
    pub fn from_map(get: impl Fn(&str) -> Option<String>) -> Self {
        let non_empty = |k: &str| get(k).filter(|v| !v.is_empty());
        let forecast_base = non_empty("FORECAST_API_BASE")
            .unwrap_or_else(|| DEFAULT_FORECAST_API_BASE.to_string());
        let forecast_base = forecast_base.trim_end_matches('/');
        let forecast_base = if forecast_base.is_empty() {
            DEFAULT_FORECAST_API_BASE
        } else {
            forecast_base
        };
        let timeout_s = match non_empty("HTTP_TIMEOUT_S") {
            None => DEFAULT_TIMEOUT_S,
            Some(raw) => match raw.trim().parse::<f64>() {
                Ok(v) if v.is_finite() && v > 0.0 => v,
                _ => {
                    eprintln!(
                        "warning: invalid HTTP_TIMEOUT_S, using default {DEFAULT_TIMEOUT_S}"
                    );
                    DEFAULT_TIMEOUT_S
                }
            },
        };
        Settings {
            google_geocode_key: non_empty("GOOGLE_GEOCODE_KEY").unwrap_or_default(),
            forecast_api_key: non_empty("FORECAST_API_KEY").unwrap_or_default(),
            forecast_api_base: forecast_base.to_string(),
            geocode_api_base: non_empty("GEOCODE_API_BASE")
                .unwrap_or_else(|| DEFAULT_GEOCODE_API_BASE.to_string()),
            timeout_s,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    fn settings(pairs: &[(&str, &str)]) -> Settings {
        let m: HashMap<String, String> = pairs
            .iter()
            .map(|(k, v)| (k.to_string(), v.to_string()))
            .collect();
        Settings::from_map(|k| m.get(k).cloned())
    }

    #[test]
    fn defaults() {
        let s = settings(&[]);
        assert_eq!(s.google_geocode_key, "");
        assert_eq!(s.forecast_api_key, "");
        assert_eq!(s.forecast_api_base, DEFAULT_FORECAST_API_BASE);
        assert_eq!(s.geocode_api_base, DEFAULT_GEOCODE_API_BASE);
        assert_eq!(s.timeout_s, DEFAULT_TIMEOUT_S);
    }

    #[test]
    fn empty_values_fall_back() {
        let s = settings(&[
            ("FORECAST_API_BASE", ""),
            ("GEOCODE_API_BASE", ""),
            ("HTTP_TIMEOUT_S", ""),
        ]);
        assert_eq!(s.forecast_api_base, DEFAULT_FORECAST_API_BASE);
        assert_eq!(s.geocode_api_base, DEFAULT_GEOCODE_API_BASE);
        assert_eq!(s.timeout_s, DEFAULT_TIMEOUT_S);
    }

    #[test]
    fn reads_values_and_strips_trailing_slash() {
        let s = settings(&[
            ("GOOGLE_GEOCODE_KEY", "g"),
            ("FORECAST_API_KEY", "f"),
            ("FORECAST_API_BASE", "http://x/forecast/"),
            ("GEOCODE_API_BASE", "http://y/geo"),
            ("HTTP_TIMEOUT_S", "2.5"),
        ]);
        assert_eq!(s.google_geocode_key, "g");
        assert_eq!(s.forecast_api_key, "f");
        assert_eq!(s.forecast_api_base, "http://x/forecast");
        assert_eq!(s.geocode_api_base, "http://y/geo");
        assert_eq!(s.timeout_s, 2.5);
    }

    #[test]
    fn bad_timeout_gives_default() {
        for bad in ["abc", "0", "-3", "NaN", "inf"] {
            assert_eq!(settings(&[("HTTP_TIMEOUT_S", bad)]).timeout_s, 10.0, "{bad}");
        }
    }
}
