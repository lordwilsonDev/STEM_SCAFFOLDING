//! Guardian Server
//!
//! Main REST API server for the Guardian Protocol.
//! Exposes endpoints for damping control, monitoring, and V-JEPA integration.

use axum::{
    extract::{Json, State},
    http::StatusCode,
    response::IntoResponse,
    routing::{get, post},
    Router,
};
use guardian::{
    types::*, 
    DampingEngine, 
    MotiaClient, 
    Oracle127, 
    VJEPABridge,
    channels,
    MAX_DELTA_HZ,
};
use std::sync::Arc;
use tokio::sync::RwLock;
use serde::{Deserialize, Serialize};
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};

/// Application state shared across handlers
struct AppState {
    damping: RwLock<DampingEngine>,
    oracle: RwLock<Oracle127>,
    motia: MotiaClient,
    vjepa: VJEPABridge,
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    // Initialize logging
    tracing_subscriber::registry()
        .with(tracing_subscriber::EnvFilter::try_from_default_env()
            .unwrap_or_else(|_| "guardian=debug,tower_http=debug".into()))
        .with(tracing_subscriber::fmt::layer())
        .init();

    tracing::info!("🧠 Guardian Protocol v4.0 - V-JEPA Semantic Industrial Control");
    tracing::info!("MAX_DELTA_HZ = ±{}", MAX_DELTA_HZ);

    // Initialize components
    let redis_url = std::env::var("REDIS_URL").unwrap_or_else(|_| "redis://127.0.0.1/".to_string());
    let vjepa_url = std::env::var("VJEPA_URL").unwrap_or_else(|_| "http://127.0.0.1:8765/vjepa".to_string());

    let motia = MotiaClient::new(&redis_url).await
        .expect("Failed to connect to Redis (Motia Brain)");
    
    tracing::info!("✅ Connected to Motia Brain (Redis)");

    let vjepa = VJEPABridge::new(&vjepa_url);
    if vjepa.health().await {
        tracing::info!("✅ V-JEPA Python bridge connected");
    } else {
        tracing::warn!("⚠️ V-JEPA Python bridge unavailable, using fallback heuristics");
    }

    let state = Arc::new(AppState {
        damping: RwLock::new(DampingEngine::new()),
        oracle: RwLock::new(Oracle127::new()),
        motia,
        vjepa,
    });

    // Build router
    let app = Router::new()
        .route("/health", get(health_handler))
        .route("/api/v1/damping", post(damping_handler))
        .route("/api/v1/sensor", post(sensor_handler))
        .route("/api/v1/oracle/validate", post(validate_handler))
        .route("/api/v1/stats", get(stats_handler))
        .route("/api/v1/meaning", get(meaning_handler))
        .with_state(state);

    // Start server
    let addr = std::env::var("GUARDIAN_ADDR").unwrap_or_else(|_| "127.0.0.1:8080".to_string());
    let listener = tokio::net::TcpListener::bind(&addr).await?;
    tracing::info!("🚀 Guardian Server listening on {}", addr);

    axum::serve(listener, app).await?;

    Ok(())
}

/// Health check endpoint
async fn health_handler(State(state): State<Arc<AppState>>) -> impl IntoResponse {
    let redis_ok = state.motia.ping().await.unwrap_or(false);
    let vjepa_ok = state.vjepa.health().await;
    
    let status = if redis_ok { StatusCode::OK } else { StatusCode::SERVICE_UNAVAILABLE };
    
    (status, Json(serde_json::json!({
        "status": if redis_ok { "healthy" } else { "degraded" },
        "redis": redis_ok,
        "vjepa": vjepa_ok,
        "version": "4.0.0",
        "max_delta_hz": MAX_DELTA_HZ
    })))
}

/// Damping request
#[derive(Deserialize)]
struct DampingRequest {
    sensor_readings: Vec<SensorReading>,
    thermal_c: Option<f64>,
}

/// Damping response
#[derive(Serialize)]
struct DampingResponse {
    command: Option<DampingCommand>,
    verdict: Option<OracleVerdict>,
    meaning: VibrationMeaningVector,
}

/// Process sensor data and calculate damping
async fn damping_handler(
    State(state): State<Arc<AppState>>,
    Json(request): Json<DampingRequest>,
) -> impl IntoResponse {
    // Process through V-JEPA
    let meaning = match state.vjepa.process(&request.sensor_readings, &[]).await {
        Ok(m) => m,
        Err(e) => {
            tracing::error!("V-JEPA processing failed: {}", e);
            return (StatusCode::INTERNAL_SERVER_ERROR, Json(serde_json::json!({
                "error": format!("V-JEPA processing failed: {}", e)
            }))).into_response();
        }
    };

    // Publish meaning to Redis
    if let Err(e) = state.motia.publish_meaning(&meaning).await {
        tracing::warn!("Failed to publish meaning: {}", e);
    }

    // Calculate damping
    let command = {
        let mut damping = state.damping.write().await;
        damping.calculate_damping(&meaning)
    };

    // Validate with Oracle
    let verdict = if let Some(ref cmd) = command {
        let mut oracle = state.oracle.write().await;
        Some(oracle.validate(cmd, request.thermal_c))
    } else {
        None
    };

    // Publish to Redis
    if let Some(ref cmd) = command {
        let _ = state.motia.publish_damping_command(cmd).await;
    }
    if let Some(ref v) = verdict {
        let _ = state.motia.publish_oracle_verdict(v).await;
    }

    (StatusCode::OK, Json(DampingResponse {
        command,
        verdict,
        meaning,
    })).into_response()
}

/// Sensor data submission
async fn sensor_handler(
    State(state): State<Arc<AppState>>,
    Json(readings): Json<Vec<SensorReading>>,
) -> impl IntoResponse {
    let meaning = match state.vjepa.process(&readings, &[]).await {
        Ok(m) => m,
        Err(e) => {
            return (StatusCode::INTERNAL_SERVER_ERROR, Json(serde_json::json!({
                "error": format!("{}", e)
            }))).into_response();
        }
    };

    // Publish semantic data
    let _ = state.motia.publish_meaning(&meaning).await;
    let _ = state.motia.publish_confidence(meaning.confidence, meaning.is_blue()).await;
    let _ = state.motia.publish_physical_abstraction(
        meaning.physical_abstraction,
        meaning.rotor_stress,
        meaning.bearing_condition
    ).await;

    (StatusCode::OK, Json(meaning)).into_response()
}

/// Validate command with Oracle
#[derive(Deserialize)]
struct ValidateRequest {
    command: DampingCommand,
    thermal_c: Option<f64>,
}

async fn validate_handler(
    State(state): State<Arc<AppState>>,
    Json(request): Json<ValidateRequest>,
) -> impl IntoResponse {
    let mut oracle = state.oracle.write().await;
    let verdict = oracle.validate(&request.command, request.thermal_c);
    
    let _ = state.motia.publish_oracle_verdict(&verdict).await;
    
    Json(verdict)
}

/// Get statistics
async fn stats_handler(State(state): State<Arc<AppState>>) -> impl IntoResponse {
    let damping = state.damping.read().await;
    let oracle = state.oracle.read().await;
    let damping_cycles = state.motia.get_damping_cycles().await.unwrap_or(0);
    
    let stats = damping.stats();
    
    Json(serde_json::json!({
        "damping": {
            "total_commands": stats.total_commands,
            "avg_delta_hz": stats.avg_delta_hz,
            "avg_confidence": stats.avg_confidence,
            "cumulative_delta": stats.cumulative_delta,
            "max_delta_clamped": stats.max_delta_clamped
        },
        "oracle": {
            "approval_rate": oracle.approval_rate()
        },
        "cycles": damping_cycles
    }))
}

/// Get current meaning
async fn meaning_handler(State(state): State<Arc<AppState>>) -> impl IntoResponse {
    // Return a sample meaning vector
    let meaning = VibrationMeaningVector::new();
    Json(meaning)
}
