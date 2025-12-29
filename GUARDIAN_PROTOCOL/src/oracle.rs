//! Oracle127 - Safety Enforcement Layer
//!
//! Final validator for all damping commands.
//! Named after the 127 rule (maximum safe TTL).

use crate::types::*;
use crate::{MAX_DELTA_HZ, MIN_CONFIDENCE_THRESHOLD};
use chrono::Utc;
use uuid::Uuid;

/// Oracle127 Safety Validator
pub struct Oracle127 {
    /// Maximum thermal temperature (Celsius)
    max_thermal_c: f64,
    /// Require Blue confidence for action
    require_blue: bool,
    /// Action history for livelock detection
    action_history: Vec<OracleVerdict>,
    /// Maximum actions per second
    max_actions_per_second: u32,
    /// Livelock detection window (seconds)
    livelock_window_seconds: u64,
}

impl Oracle127 {
    pub fn new() -> Self {
        Self {
            max_thermal_c: 80.0,
            require_blue: true,
            action_history: Vec::new(),
            max_actions_per_second: 100,
            livelock_window_seconds: 5,
        }
    }

    /// Validate a damping command
    /// Returns (approved, verdict)
    pub fn validate(&mut self, command: &DampingCommand, thermal_c: Option<f64>) -> OracleVerdict {
        let mut verdict = OracleVerdict {
            id: Uuid::new_v4(),
            timestamp: Utc::now(),
            action_id: command.id,
            approved: true,
            reason: String::new(),
            confidence_check: true,
            delta_hz_check: true,
            thermal_check: true,
            signature: None,
        };

        let mut reasons = Vec::new();

        // Check 1: Delta Hz within limits
        if command.delta_hz.abs() > MAX_DELTA_HZ {
            verdict.approved = false;
            verdict.delta_hz_check = false;
            reasons.push(format!(
                "VIOLATION: delta_hz {:.2} exceeds MAX_DELTA_HZ ±{:.0}",
                command.delta_hz, MAX_DELTA_HZ
            ));
        }

        // Check 2: Confidence threshold
        if self.require_blue && command.confidence < MIN_CONFIDENCE_THRESHOLD {
            verdict.approved = false;
            verdict.confidence_check = false;
            reasons.push(format!(
                "VIOLATION: confidence {:.2} below threshold {:.2} (Red dots)",
                command.confidence, MIN_CONFIDENCE_THRESHOLD
            ));
        }

        // Check 3: Thermal limit
        if let Some(temp) = thermal_c {
            if temp > self.max_thermal_c {
                verdict.approved = false;
                verdict.thermal_check = false;
                reasons.push(format!(
                    "VIOLATION: thermal {:.1}°C exceeds limit {:.1}°C",
                    temp, self.max_thermal_c
                ));
            }
        }

        // Check 4: Livelock detection
        if self.detect_livelock() {
            verdict.approved = false;
            reasons.push("LIVELOCK: Too many rapid oscillating commands detected".to_string());
        }

        // Check 5: Emergency stop source always approved
        if command.source == DampingSource::EmergencyStop {
            verdict.approved = true;
            verdict.confidence_check = true;
            verdict.delta_hz_check = true;
            verdict.thermal_check = true;
            reasons.clear();
            reasons.push("EMERGENCY STOP: Override all checks".to_string());
        }

        verdict.reason = if reasons.is_empty() {
            "All safety checks passed".to_string()
        } else {
            reasons.join("; ")
        };

        // Track history
        self.action_history.push(verdict.clone());
        self.prune_history();

        verdict
    }

    /// Detect livelock (rapid oscillating commands)
    fn detect_livelock(&self) -> bool {
        let now = Utc::now();
        let cutoff = now - chrono::Duration::seconds(self.livelock_window_seconds as i64);
        
        let recent_count = self.action_history
            .iter()
            .filter(|v| v.timestamp > cutoff)
            .count();

        recent_count as u32 > self.max_actions_per_second * self.livelock_window_seconds as u32
    }

    /// Prune old history
    fn prune_history(&mut self) {
        let cutoff = Utc::now() - chrono::Duration::seconds(60);
        self.action_history.retain(|v| v.timestamp > cutoff);
    }

    /// Get recent verdicts
    pub fn recent_verdicts(&self, count: usize) -> Vec<&OracleVerdict> {
        self.action_history.iter().rev().take(count).collect()
    }

    /// Get approval rate
    pub fn approval_rate(&self) -> f64 {
        if self.action_history.is_empty() {
            return 1.0;
        }
        let approved = self.action_history.iter().filter(|v| v.approved).count();
        approved as f64 / self.action_history.len() as f64
    }

    /// Override thermal limit (for specific conditions)
    pub fn set_thermal_limit(&mut self, limit_c: f64) {
        self.max_thermal_c = limit_c;
    }

    /// Disable Blue requirement (for testing)
    pub fn set_require_blue(&mut self, require: bool) {
        self.require_blue = require;
    }
}

impl Default for Oracle127 {
    fn default() -> Self {
        Self::new()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn make_command(delta_hz: f64, confidence: f64) -> DampingCommand {
        DampingCommand {
            id: Uuid::new_v4(),
            timestamp: Utc::now(),
            delta_hz,
            confidence,
            source: DampingSource::VjepaLoveAgent,
            reasoning: "Test".to_string(),
            approved_by_oracle: false,
        }
    }

    #[test]
    fn test_valid_command() {
        let mut oracle = Oracle127::new();
        let cmd = make_command(5.0, 0.90);
        let verdict = oracle.validate(&cmd, Some(50.0));
        assert!(verdict.approved);
    }

    #[test]
    fn test_delta_hz_violation() {
        let mut oracle = Oracle127::new();
        let cmd = make_command(15.0, 0.90); // Over limit
        let verdict = oracle.validate(&cmd, None);
        assert!(!verdict.approved);
        assert!(!verdict.delta_hz_check);
    }

    #[test]
    fn test_red_confidence_violation() {
        let mut oracle = Oracle127::new();
        let cmd = make_command(5.0, 0.50); // Red
        let verdict = oracle.validate(&cmd, None);
        assert!(!verdict.approved);
        assert!(!verdict.confidence_check);
    }

    #[test]
    fn test_thermal_violation() {
        let mut oracle = Oracle127::new();
        let cmd = make_command(5.0, 0.90);
        let verdict = oracle.validate(&cmd, Some(90.0)); // Over thermal
        assert!(!verdict.approved);
        assert!(!verdict.thermal_check);
    }

    #[test]
    fn test_emergency_override() {
        let mut oracle = Oracle127::new();
        let mut cmd = make_command(15.0, 0.50); // Would fail both checks
        cmd.source = DampingSource::EmergencyStop;
        let verdict = oracle.validate(&cmd, Some(90.0)); // Thermal also over
        assert!(verdict.approved); // Emergency overrides all
    }
}
