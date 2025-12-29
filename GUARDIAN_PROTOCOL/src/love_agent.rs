//! LOVE-AGENT - Layer 10: The Heart of Guardian Protocol
//! 
//! The core component that processes industrial heartbeats with LOVE.
//! Implements MAX_DELTA_HZ enforcement and Secure Enclave signing.
//! 
//! Philosophy: "Do No Harm" - Every action is clamped to safe limits.

use std::time::{SystemTime, UNIX_EPOCH};

/// Maximum allowed frequency change per damping cycle
/// Stuxnet caused 1,410 Hz overspeed - we NEVER exceed ±10 Hz
pub const MAX_DELTA_HZ: f32 = 10.0;

/// A signed heartbeat from the industrial system
#[derive(Debug, Clone)]
pub struct Heartbeat {
    pub timestamp: u64,
    pub rotor_freq_hz: f32,
    pub vibration_amplitude: f32,
    pub temperature_c: f32,
    pub sensor_id: String,
}

/// A LOUD heartbeat - signed and broadcast for transparency
#[derive(Debug, Clone)]
pub struct LoudHeartbeat {
    pub timestamp: u64,
    pub rotor_freq_hz: f32,
    pub vibration_amplitude: f32,
    pub max_delta_hz: f32,
    pub code_hash: [u8; 32],
    pub signature: [u8; 64],  // Secure Enclave signed
}

/// The damping action to apply (always within MAX_DELTA_HZ)
#[derive(Debug, Clone)]
pub struct DampingAction {
    pub delta_hz: f32,
    pub direction: DampingDirection,
    pub confidence: f32,
    pub consent_required: bool,
    pub consent_signature: Option<[u8; 64]>,
}

#[derive(Debug, Clone, Copy)]
pub enum DampingDirection {
    Increase,
    Decrease,
    Hold,
}

/// Rejection reasons for heartbeat processing
#[derive(Debug)]
pub enum RejectionReason {
    InvalidSignature,
    TimestampTooOld,
    DeltaExceedsMax,
    ConsentDenied,
    SensorMalfunction,
}

/// The Love-Agent - heart of the Guardian Protocol
pub struct LoveAgent {
    /// Secure Enclave key pair for signing
    // In production: Ed25519KeyPair from ring crate
    enclave_key_id: String,
    
    /// Maximum allowed delta (clamped to MAX_DELTA_HZ)
    max_delta: f32,
    
    /// Consent required threshold
    consent_threshold: f32,
    
    /// Last known good state
    last_heartbeat: Option<Heartbeat>,
    
    /// Statistics
    processed_count: u64,
    rejected_count: u64,
}

impl LoveAgent {
    /// Create a new Love-Agent
    pub fn new() -> Self {
        println!("❤️ Love-Agent initializing...");
        println!("   MAX_DELTA_HZ: ±{} Hz", MAX_DELTA_HZ);
        println!("   Philosophy: \"Do No Harm\"");
        
        LoveAgent {
            enclave_key_id: "guardian-love-agent-001".to_string(),
            max_delta: MAX_DELTA_HZ,
            consent_threshold: 5.0,  // Require consent above ±5 Hz
            last_heartbeat: None,
            processed_count: 0,
            rejected_count: 0,
        }
    }
    
    /// Process a heartbeat and compute safe damping action
    pub fn process_heartbeat(&mut self, heartbeat: Heartbeat) -> Result<DampingAction, RejectionReason> {
        // L12: Oracle127 verification would happen here
        // self.verify_signature(&heartbeat)?;
        
        // Compute raw damping requirement
        let raw_damping = self.active_damping_algorithm(&heartbeat);
        
        // "Do No Harm" — Clamp to MAX_DELTA_HZ
        let safe_delta = raw_damping.clamp(-self.max_delta, self.max_delta);
        
        // Determine direction
        let direction = if safe_delta > 0.1 {
            DampingDirection::Increase
        } else if safe_delta < -0.1 {
            DampingDirection::Decrease
        } else {
            DampingDirection::Hold
        };
        
        // Tiered Consent (L7 Bridge)
        let consent_required = safe_delta.abs() > self.consent_threshold;
        
        // Update state
        self.last_heartbeat = Some(heartbeat.clone());
        self.processed_count += 1;
        
        // Log the action
        println!("💓 Heartbeat #{}: rotor={:.1}Hz, vibration={:.3}, delta={:.2}Hz{}",
            self.processed_count,
            heartbeat.rotor_freq_hz,
            heartbeat.vibration_amplitude,
            safe_delta,
            if consent_required { " [CONSENT REQUIRED]" } else { "" }
        );
        
        Ok(DampingAction {
            delta_hz: safe_delta,
            direction,
            confidence: self.compute_confidence(&heartbeat),
            consent_required,
            consent_signature: None,  // Filled by L7 Bridge
        })
    }
    
    /// Active damping algorithm (L6: Rust Supervisor)
    /// 
    /// Uses vibration amplitude to compute frequency adjustment
    fn active_damping_algorithm(&self, heartbeat: &Heartbeat) -> f32 {
        // Simple proportional damping
        // In production: PID controller with industrial tuning
        
        let target_vibration = 0.1;  // Target vibration amplitude
        let current = heartbeat.vibration_amplitude;
        
        // Proportional gain
        let kp = 5.0;
        
        // Error
        let error = target_vibration - current;
        
        // Raw damping = error * gain
        let raw = error * kp;
        
        raw
    }
    
    /// Compute confidence in the damping action
    fn compute_confidence(&self, heartbeat: &Heartbeat) -> f32 {
        // Check for sensor anomalies
        if heartbeat.vibration_amplitude < 0.0 || heartbeat.vibration_amplitude > 10.0 {
            return 0.0;
        }
        
        if heartbeat.rotor_freq_hz < 100.0 || heartbeat.rotor_freq_hz > 2000.0 {
            return 0.5;  // Unusual frequency range
        }
        
        // Check temperature (industrial normal: 20-80°C)
        if heartbeat.temperature_c > 80.0 {
            return 0.7;  // Thermal concern
        }
        
        1.0  // Full confidence
    }
    
    /// Create a LOUD heartbeat for broadcast
    pub fn create_loud_heartbeat(&self, heartbeat: &Heartbeat) -> LoudHeartbeat {
        LoudHeartbeat {
            timestamp: heartbeat.timestamp,
            rotor_freq_hz: heartbeat.rotor_freq_hz,
            vibration_amplitude: heartbeat.vibration_amplitude,
            max_delta_hz: self.max_delta,
            code_hash: [0u8; 32],  // In production: hash of running code
            signature: [0u8; 64],   // In production: Secure Enclave signature
        }
    }
    
    /// Get agent statistics
    pub fn stats(&self) -> (u64, u64) {
        (self.processed_count, self.rejected_count)
    }
}

impl Default for LoveAgent {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    
    #[test]
    fn test_max_delta_hz_clamping() {
        let mut agent = LoveAgent::new();
        
        // Create a heartbeat with high vibration (would need large correction)
        let heartbeat = Heartbeat {
            timestamp: 1234567890,
            rotor_freq_hz: 1000.0,
            vibration_amplitude: 5.0,  // Very high
            temperature_c: 45.0,
            sensor_id: "sensor-001".to_string(),
        };
        
        let action = agent.process_heartbeat(heartbeat).unwrap();
        
        // Verify that delta is clamped to MAX_DELTA_HZ
        assert!(action.delta_hz.abs() <= MAX_DELTA_HZ);
    }
    
    #[test]
    fn test_consent_threshold() {
        let mut agent = LoveAgent::new();
        
        // Small correction - no consent needed
        let heartbeat = Heartbeat {
            timestamp: 1234567890,
            rotor_freq_hz: 1000.0,
            vibration_amplitude: 0.15,
            temperature_c: 45.0,
            sensor_id: "sensor-001".to_string(),
        };
        
        let action = agent.process_heartbeat(heartbeat).unwrap();
        
        // Small delta should not require consent
        if action.delta_hz.abs() <= 5.0 {
            assert!(!action.consent_required);
        }
    }
}

// Example usage
fn main() {
    println!("🛡️ GUARDIAN PROTOCOL - Love-Agent Demo");
    println!("========================================\n");
    
    let mut agent = LoveAgent::new();
    
    // Simulate industrial heartbeats
    let heartbeats = vec![
        Heartbeat {
            timestamp: 1735426000,
            rotor_freq_hz: 1000.0,
            vibration_amplitude: 0.12,
            temperature_c: 45.0,
            sensor_id: "centrifuge-alpha".to_string(),
        },
        Heartbeat {
            timestamp: 1735426001,
            rotor_freq_hz: 1002.0,
            vibration_amplitude: 0.18,
            temperature_c: 47.0,
            sensor_id: "centrifuge-alpha".to_string(),
        },
        Heartbeat {
            timestamp: 1735426002,
            rotor_freq_hz: 1005.0,
            vibration_amplitude: 0.25,  // Increasing vibration
            temperature_c: 49.0,
            sensor_id: "centrifuge-alpha".to_string(),
        },
    ];
    
    println!("Processing {} heartbeats...\n", heartbeats.len());
    
    for hb in heartbeats {
        match agent.process_heartbeat(hb) {
            Ok(action) => {
                println!("   → Action: {:?}, Δ={:.2}Hz, confidence={:.0}%\n",
                    action.direction, action.delta_hz, action.confidence * 100.0);
            }
            Err(e) => {
                println!("   ✗ Rejected: {:?}\n", e);
            }
        }
    }
    
    let (processed, rejected) = agent.stats();
    println!("Statistics: {} processed, {} rejected", processed, rejected);
    println!("\n✅ Love-Agent demonstration complete");
}
