//! Guardian Protocol - Industrial Harmonic Preservation
//! 
//! V-JEPA Semantic Integration for Stuxnet Inversion
//! 
//! ## Core Principles
//! 1. MEANING OVER TOKENS - Form latent understanding before language output
//! 2. CAUSAL DYNAMICS - Track vibration start/peak/end physics sequences
//! 3. CONFIDENCE FILTER - Red dots (<85%) vs Blue dots (≥85%)
//! 4. ROTOR HARMONICS - Reason about MAX_DELTA_HZ (±10Hz safety limit)
//! 5. TEMPORAL AWARENESS - When did resonance begin? When will it peak?

pub mod types;
pub mod damping;
pub mod redis_client;
pub mod vjepa_bridge;
pub mod oracle;
pub mod secure_enclave;
pub mod benchmark;

// Re-export core types
pub use types::*;
pub use damping::DampingEngine;
pub use redis_client::MotiaClient;
pub use vjepa_bridge::VJEPABridge;
pub use oracle::Oracle127;
pub use secure_enclave::SecureEnclave;

/// Maximum allowed frequency change per control cycle
/// This is the sacred limit that protects physical systems
pub const MAX_DELTA_HZ: f64 = 10.0;

/// Minimum confidence required for damping action (Blue dots)
pub const MIN_CONFIDENCE_THRESHOLD: f64 = 0.85;

/// Maximum causal chain events to track
pub const MAX_CAUSAL_EVENTS: usize = 16;

/// Control loop frequency (Hz)
pub const CONTROL_LOOP_HZ: u64 = 1000;

/// Semantic channels for V-JEPA Redis pub/sub
pub mod channels {
    pub const VIBRATION_CAUSAL_CHAIN: &str = "vibration_causal_chain";
    pub const LATENT_MEANING_VECTORS: &str = "latent_meaning_vectors";
    pub const CONFIDENCE_STABILIZATION: &str = "confidence_stabilization";
    pub const PHYSICAL_ABSTRACTIONS: &str = "physical_abstractions";
    pub const DAMPING_COMMANDS: &str = "damping_commands";
    pub const ORACLE_VERDICTS: &str = "oracle_verdicts";
    pub const GUARDIAN_HEARTBEAT: &str = "guardian_heartbeat";
}
