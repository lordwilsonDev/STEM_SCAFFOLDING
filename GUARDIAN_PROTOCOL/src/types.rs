//! Guardian Protocol Type Definitions
//! 
//! These types represent the core data structures for V-JEPA semantic reasoning
//! and industrial harmonic protection.

use serde::{Deserialize, Serialize};
use chrono::{DateTime, Utc};
use uuid::Uuid;

/// Causal event types in the vibration lifecycle
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum CausalEventType {
    VibrationStart,
    VibrationPeak,
    VibrationEnd,
    ResonanceDetected,
    DampingApplied,
    StabilizationAchieved,
    ConfidenceThresholdCrossed,
    PhysicalAbstractionUpdated,
}

/// A single causal event in the vibration timeline
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CausalEvent {
    pub id: Uuid,
    pub event_type: CausalEventType,
    pub timestamp: DateTime<Utc>,
    pub frequency_hz: f64,
    pub amplitude: f64,
    pub confidence: f64,
    pub metadata: Option<serde_json::Value>,
}

impl CausalEvent {
    pub fn new(event_type: CausalEventType, frequency_hz: f64, amplitude: f64) -> Self {
        Self {
            id: Uuid::new_v4(),
            event_type,
            timestamp: Utc::now(),
            frequency_hz,
            amplitude,
            confidence: 0.0,
            metadata: None,
        }
    }

    pub fn with_confidence(mut self, confidence: f64) -> Self {
        self.confidence = confidence;
        self
    }
}

/// V-JEPA Vibration Meaning Vector
/// This is the core semantic representation - NOT tokens!
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VibrationMeaningVector {
    pub id: Uuid,
    pub timestamp: DateTime<Utc>,
    
    /// Causal chain of events (max 16)
    pub causal_chain: Vec<CausalEvent>,
    
    /// Physical abstraction level (0.0 = stable, 1.0 = critical)
    pub physical_abstraction: f64,
    
    /// Rotor stress estimation
    pub rotor_stress: f64,
    
    /// Bearing condition (0.0 = perfect, 1.0 = failed)
    pub bearing_condition: f64,
    
    /// Overall confidence (Red < 0.85, Blue >= 0.85)
    pub confidence: f64,
    
    /// Recommended damping action
    pub damping_prediction: f64,
    
    /// Human-readable reasoning trace
    pub reasoning_trace: String,
    
    /// Latent embedding vector (from V-JEPA encoder)
    /// In real implementation, this would be 1024-dim float vector
    pub latent_embedding: Option<Vec<f32>>,
}

impl VibrationMeaningVector {
    pub fn new() -> Self {
        Self {
            id: Uuid::new_v4(),
            timestamp: Utc::now(),
            causal_chain: Vec::new(),
            physical_abstraction: 0.0,
            rotor_stress: 0.0,
            bearing_condition: 0.0,
            confidence: 0.0,
            damping_prediction: 0.0,
            reasoning_trace: String::new(),
            latent_embedding: None,
        }
    }

    /// Check if confidence is "Blue" (stable, actionable)
    pub fn is_blue(&self) -> bool {
        self.confidence >= 0.85
    }

    /// Check if confidence is "Red" (unstable, needs more data)
    pub fn is_red(&self) -> bool {
        self.confidence < 0.85
    }

    /// Add a causal event to the chain
    pub fn add_event(&mut self, event: CausalEvent) {
        if self.causal_chain.len() >= 16 {
            self.causal_chain.remove(0); // Remove oldest
        }
        self.causal_chain.push(event);
    }
}

impl Default for VibrationMeaningVector {
    fn default() -> Self {
        Self::new()
    }
}

/// Sensor reading from industrial equipment
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SensorReading {
    pub timestamp: DateTime<Utc>,
    pub frequency_hz: f64,
    pub amplitude: f64,
    pub temperature_c: f64,
    pub sensor_id: String,
}

/// Damping command issued by Love-Agent
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DampingCommand {
    pub id: Uuid,
    pub timestamp: DateTime<Utc>,
    pub delta_hz: f64,
    pub confidence: f64,
    pub source: DampingSource,
    pub reasoning: String,
    pub approved_by_oracle: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum DampingSource {
    VjepaLoveAgent,
    ClassicLoveAgent,
    ManualOverride,
    EmergencyStop,
}

/// Oracle127 verdict on a proposed action
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OracleVerdict {
    pub id: Uuid,
    pub timestamp: DateTime<Utc>,
    pub action_id: Uuid,
    pub approved: bool,
    pub reason: String,
    pub confidence_check: bool,
    pub delta_hz_check: bool,
    pub thermal_check: bool,
    pub signature: Option<Vec<u8>>,
}

/// Guardian heartbeat for monitoring
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct GuardianHeartbeat {
    pub timestamp: DateTime<Utc>,
    pub layer: u8,
    pub component: String,
    pub status: ComponentStatus,
    pub metrics: HeartbeatMetrics,
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "snake_case")]
pub enum ComponentStatus {
    Healthy,
    Degraded,
    Critical,
    Offline,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HeartbeatMetrics {
    pub latency_us: u64,
    pub memory_mb: u64,
    pub cpu_percent: f64,
    pub damping_cycles: u64,
    pub confidence_avg: f64,
}
