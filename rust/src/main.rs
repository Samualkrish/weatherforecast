use weather_api::app::{build_client, router};
use weather_api::config::Settings;

async fn shutdown_signal() {
    let ctrl_c = async {
        let _ = tokio::signal::ctrl_c().await;
    };
    #[cfg(unix)]
    let terminate = async {
        match tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate()) {
            Ok(mut s) => {
                s.recv().await;
            }
            Err(_) => std::future::pending::<()>().await,
        }
    };
    #[cfg(not(unix))]
    let terminate = std::future::pending::<()>();
    tokio::select! {
        _ = ctrl_c => {},
        _ = terminate => {},
    }
}

#[tokio::main]
async fn main() {
    let settings = Settings::from_env();
    let client = build_client(&settings);
    let app = router(settings, client);
    let listener = match tokio::net::TcpListener::bind("0.0.0.0:5000").await {
        Ok(l) => l,
        Err(e) => {
            eprintln!("failed to bind 0.0.0.0:5000: {e}");
            std::process::exit(1);
        }
    };
    println!("weather-api listening on 0.0.0.0:5000");
    if let Err(e) = axum::serve(listener, app)
        .with_graceful_shutdown(shutdown_signal())
        .await
    {
        eprintln!("server error: {e}");
        std::process::exit(1);
    }
}
