//! Damping Engine
//! 
//! Core control logic for harmonic preservation with MAX_DELTA_HZ safety.

use crate::types::*;
use crate::{MAX_DELTA_HZ, MIN_CONFIDENCE_THRESHOLD};
use chrono::Utc;
use uuid::Uuid;

/// The Damping Engine calculates safe frequency adjustments
pub struct DampingEngine {
    /// History of recent damping commands
    history: Vec<DampingCommand>,
    /// Maximum history size
    max_history: usize,
    /// Cumulative damping applied this session
    cumulative_delta: f64,
}

impl DampingEngine {
    pub fn new() -> Self {
        Self {
            history: Vec::new(),
            max_history: 100,
            cumulative_delta: 0.0,
        }
    }

    /// Calculate damping adjustment from V-JEPA meaning vector
    /// 
    /// This is the LOVE-AGENT's core function:
    /// - Reads semantic meaning (not tokens!)
    /// - Applies physical intuition
    /// - Clamps to MAX_DELTA_HZ for safety
    pub fn calculate_damping(&mut self, meaning: &VibrationMeaningVector) -> Option<DampingCommand> {
        // Only act on Blue confidence (≥85%)
        if meaning.is_red() {
            tracing::debug!(
                confidence = meaning.confidence,
                "Skipping damping - Red confidence (unstable)"
            );
            return None;
        }

        // Physical intuition: stress × abstraction = severity
        let severity = meaning.rotor_stress * meaning.physical_abstraction;
        
        // Base damping from V-JEPA prediction (already clamped in bridge)
        let mut delta_hz = meaning.damping_prediction;
        
        // Apply severity scaling
        delta_hz *= 1.0 + severity;
        
        // SACRED SAFETY: Clamp to MAX_DELTA_HZ
        delta_hz = delta_hz.clamp(-MAX_DELTA_HZ, MAX_DELTA_HZ);
        
        // Check for resonance - emergency scaling
        if self.detect_resonance(&meaning.causal_chain) {
            tracing::warn!("Resonance detected - applying emergency damping");
            // Still respect MAX_DELTA_HZ even in emergency
            delta_hz = if delta_hz >= 0.0 { MAX_DELTA_HZ } else { -MAX_DELTA_HZ };
        }
        
        let command = DampingCommand {
            id: Uuid::new_v4(),
            timestamp: Utc::now(),
            delta_hz,
            confidence: meaning.confidence,
            source: DampingSource::VjepaLoveAgent,
            reasoning: self.generate_reasoning(meaning, delta_hz),
            approved_by_oracle: false, // Will be set by Oracle127
        };
        
        // Track history
        self.history.push(command.clone());
        if self.history.len() > self.max_history {
            self.history.remove(0);
        }
        self.cumulative_delta += delta_hz.abs();
        
        Some(command)
    }

    /// Detect resonance from causal chain
    fn detect_resonance(&self, chain: &[CausalEvent]) -> bool {
        chain.iter().any(|e| e.event_type == CausalEventType::ResonanceDetected)
    }

    /// Generate human-readable reasoning trace
    fn generate_reasoning(&self, meaning: &VibrationMeaningVector, delta_hz: f64) -> String {
        let direction = if delta_hz >= 0.0 { "increase" } else { "decrease" };
        let magnitude = delta_hz.abs();
        
        format!(
            "V-JEPA Analysis: Rotor stress {:.2}, Physical abstraction {:.2}. \
             Confidence {:.0}% (Blue). Recommending {} of {:.2} Hz. \
             Causal chain: {} events tracked. {}",
            meaning.rotor_stress,
            meaning.physical_abstraction,
            meaning.confidence * 100.0,
            direction,
            magnitude,
            meaning.causal_chain.len(),
            meaning.reasoning_trace
        )
    }

    /// Get damping statistics
    pub fn stats(&self) -> DampingStats {
        let recent = &self.history;
        let avg_delta = if recent.is_empty() {
            0.0
        } else {
            recent.iter().map(|c| c.delta_hz.abs()).sum::<f64>() / recent.len() as f64
        };
        
        let avg_confidence = if recent.is_empty() {
            0.0
        } else {
            recent.iter().map(|c| c.confidence).sum::<f64>() / recent.len() as f64
        };

        DampingStats {
            total_commands: self.history.len(),
            avg_delta_hz: avg_delta,
            avg_confidence,
            cumulative_delta: self.cumulative_delta,
            max_delta_clamped: recent.iter().filter(|c| c.delta_hz.abs() >= MAX_DELTA_HZ * 0.95).count(),
        }
    }
}

impl Default for DampingEngine {
    fn default() -> Self {
        Self::new()
    }
}

#[derive(Debug, Clone)]
pub struct DampingStats {
    pub total_commands: usize,
    pub avg_delta_hz: f64,
    pub avg_confidence: f64,
    pub cumulative_delta: f64,
    pub max_delta_clamped: usize,
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_red_confidence_no_action() {
        let mut engine = DampingEngine::new();
        let mut meaning = VibrationMeaningVector::new();
        meaning.confidence = 0.5; // Red
        meaning.damping_prediction = 5.0;
        
        assert!(engine.calculate_damping(&meaning).is_none());
    }

    #[test]
    fn test_blue_confidence_action() {
        let mut engine = DampingEngine::new();
        let mut meaning = VibrationMeaningVector::new();
        meaning.confidence = 0.90; // Blue
        meaning.damping_prediction = 5.0;
        
        let cmd = engine.calculate_damping(&meaning);
        assert!(cmd.is_some());
        assert!(cmd.unwrap().delta_hz <= MAX_DELTA_HZ);
    }

    #[test]
    fn test_max_delta_clamping() {
        let mut engine = DampingEngine::new();
        let mut meaning = VibrationMeaningVector::new();
        meaning.confidence = 0.95;
        meaning.damping_prediction = 100.0; // Way over limit
        meaning.rotor_stress = 1.0;
        meaning.physical_abstraction = 1.0;
        
        let cmd = engine.calculate_damping(&meaning).unwrap();
        assert_eq!(cmd.delta_hz, MAX_DELTA_HZ); // Clamped!
    }
}
