//! =============================================================================
//! Latent Guardian - Main Entry Point
//! =============================================================================
//! 
//! V-JEPA Code-to-Code System
//! 
//! Pipeline:
//! 1. Sensor Ingest: Poll vibration DAQ
//! 2. Signal Processing: STFT -> Spectrogram
//! 3. MLX Bridge: Send to V-JEPA encoder
//! 4. Secure Signing: SEP cryptographic attestation
//! 5. Vector Storage: Redis with HNSW indexing
//! 
//! The Latent Guardian ensures that the AI's world model
//! remains tamper-proof and verifiable.
//! =============================================================================

mod signal;
mod secure_enclave;
mod vector_store;

use anyhow::Result;
use std::sync::Arc;
use tokio::sync::Mutex;
use tracing::{info, warn, error, debug};
use chrono::Utc;

use signal::{StftConfig, StftProcessor};
use secure_enclave::LatentGuardian;
use vector_store::{VectorStore, VectorMetadata};

/// MLX Bridge client for V-JEPA inference
struct MlxBridge {
    url: String,
    client: reqwest::Client,
}

impl MlxBridge {
    fn new(url: &str) -> Self {
        Self {
            url: url.to_string(),
            client: reqwest::Client::new(),
        }
    }
    
    /// Send spectrogram video to V-JEPA and get latent vector
    async fn encode(&self, video_data: &[f32]) -> Result<Vec<u8>> {
        // Convert f32 to bytes for transmission
        let bytes: Vec<u8> = video_data
            .iter()
            .flat_map(|f| f.to_le_bytes())
            .collect();
        
        let response = self.client
            .post(format!("{}/encode", self.url))
            .header("Content-Type", "application/octet-stream")
            .body(bytes)
            .send()
            .await?;
        
        if !response.status().is_success() {
            anyhow::bail!("MLX Bridge returned error: {}", response.status());
        }
        
        let latent = response.bytes().await?.to_vec();
        
        Ok(latent)
    }
    
    /// Check MLX Bridge health
    async fn health_check(&self) -> Result<bool> {
        let response = self.client
            .get(format!("{}/health", self.url))
            .send()
            .await?;
        
        Ok(response.status().is_success())
    }
}

/// Simulated vibration sensor input
async fn simulate_sensor_input(sample_rate: u32, duration_ms: u64) -> Vec<f32> {
    use std::f32::consts::PI;
    
    let samples = (sample_rate as u64 * duration_ms / 1000) as usize;
    
    // Simulate rotating machinery with some harmonics
    (0..samples)
        .map(|i| {
            let t = i as f32 / sample_rate as f32;
            let base_freq = 30.0; // 30 Hz = 1800 RPM
            
            // Fundamental + harmonics
            let signal = 0.5 * (2.0 * PI * base_freq * t).sin()
                + 0.2 * (2.0 * PI * 2.0 * base_freq * t).sin()
                + 0.1 * (2.0 * PI * 3.0 * base_freq * t).sin();
            
            // Add some random noise
            let noise = 0.05 * (rand::random::<f32>() - 0.5);
            
            signal + noise
        })
        .collect()
}

/// Main processing loop
async fn run_guardian(
    mlx_url: &str,
    redis_url: &str,
    sensor_id: &str,
) -> Result<()> {
    info!("Initializing Latent Guardian...");
    
    // Initialize components
    let stft_config = StftConfig::default();
    let mut stft_processor = StftProcessor::new(stft_config.clone());
    
    let guardian = LatentGuardian::new()?;
    info!("Secure signing initialized");
    
    // Optional: Vector store
    let vector_store = match VectorStore::new(redis_url).await {
        Ok(store) => {
            info!("Connected to Redis at {}", redis_url);
            Some(Arc::new(Mutex::new(store)))
        }
        Err(e) => {
            warn!("Redis not available: {}. Running without persistence.", e);
            None
        }
    };
    
    // Optional: MLX Bridge
    let mlx = MlxBridge::new(mlx_url);
    let mlx_available = mlx.health_check().await.unwrap_or(false);
    
    if mlx_available {
        info!("MLX Bridge connected at {}", mlx_url);
    } else {
        warn!("MLX Bridge not available. Using dummy latent generation.");
    }
    
    info!("Starting main processing loop...");
    
    let mut cycle = 0u64;
    
    loop {
        cycle += 1;
        
        // 1. Sensor Ingest
        debug!("Cycle {}: Polling sensor...", cycle);
        let signal = simulate_sensor_input(stft_config.sample_rate, 1000).await;
        
        // 2. Signal Processing -> Spectrogram Video
        debug!("Cycle {}: Processing signal...", cycle);
        let video = stft_processor.create_video(&signal, 16, 224);
        
        // 3. MLX Bridge -> Latent Vector
        let latent: Vec<u8> = if mlx_available {
            match mlx.encode(&video).await {
                Ok(l) => l,
                Err(e) => {
                    error!("MLX encoding failed: {}", e);
                    vec![0u8; 2048] // Fallback: empty latent
                }
            }
        } else {
            // Dummy latent for testing without MLX
            vec![0u8; 2048]
        };
        
        // 4. Secure Signing
        debug!("Cycle {}: Signing latent...", cycle);
        let signed = guardian.sign_latent(&latent, sensor_id)?;
        
        // 5. Verification
        if !guardian.verify_latent(&signed)? {
            error!("CRITICAL: Latent verification failed! Possible tampering.");
            continue;
        }
        
        // 6. Vector Storage
        if let Some(ref store) = vector_store {
            let metadata = VectorMetadata {
                machine_id: "turbine_001".to_string(),
                rpm: 1800.0,
                load_percent: 75.0,
                temperature_c: 45.0,
                fault_label: None,
            };
            
            if let Err(e) = store.lock().await.store_latent(&signed, Some(metadata)).await {
                warn!("Failed to store latent: {}", e);
            } else {
                debug!("Cycle {}: Stored latent {}", cycle, signed.id);
            }
        }
        
        // Log progress every 10 cycles
        if cycle % 10 == 0 {
            info!(
                "Processed {} cycles | Latest: {} | Latent size: {} bytes",
                cycle,
                signed.timestamp.format("%H:%M:%S"),
                latent.len()
            );
        }
        
        // Sleep for next cycle (targeting ~20 Hz = 50ms)
        tokio::time::sleep(tokio::time::Duration::from_millis(50)).await;
    }
}

#[tokio::main]
async fn main() -> Result<()> {
    // Initialize logging
    tracing_subscriber::fmt()
        .with_env_filter(
            tracing_subscriber::EnvFilter::from_default_env()
                .add_directive("latent_guardian=info".parse()?)
        )
        .init();
    
    println!();
    println!("╔══════════════════════════════════════════════════════════════╗");
    println!("║  🛡️ LATENT GUARDIAN - V-JEPA Code-to-Code                    ║");
    println!("║  Secure Latent Space Protection for Apple Silicon            ║");
    println!("╚══════════════════════════════════════════════════════════════╝");
    println!();
    
    // Configuration
    let mlx_url = std::env::var("MLX_URL")
        .unwrap_or_else(|_| "http://127.0.0.1:8888".to_string());
    let redis_url = std::env::var("REDIS_URL")
        .unwrap_or_else(|_| "redis://127.0.0.1/".to_string());
    let sensor_id = std::env::var("SENSOR_ID")
        .unwrap_or_else(|_| "vib_sensor_001".to_string());
    
    info!("Configuration:");
    info!("  MLX URL:   {}", mlx_url);
    info!("  Redis URL: {}", redis_url);
    info!("  Sensor ID: {}", sensor_id);
    println!();
    
    run_guardian(&mlx_url, &redis_url, &sensor_id).await
}
