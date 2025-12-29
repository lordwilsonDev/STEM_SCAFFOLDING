//! V-JEPA Python Bridge
//!
//! Communicates with the V-JEPA Python inference server via Unix Domain Socket or HTTP.
//! This allows using the actual V-JEPA model from the facebookresearch/jepa repo.

use crate::types::*;
use crate::MAX_DELTA_HZ;
use anyhow::{Context, Result};
use serde::{Deserialize, Serialize};
use std::time::Duration;

/// V-JEPA Bridge for Python inference
pub struct VJEPABridge {
    /// HTTP endpoint for V-JEPA Python server
    endpoint: String,
    /// HTTP client
    client: reqwest::Client,
    /// Fallback to local heuristics if Python unavailable
    fallback_enabled: bool,
}

/// Request to V-JEPA Python server
#[derive(Debug, Serialize)]
pub struct VJEPARequest {
    pub sensor_readings: Vec<SensorReading>,
    pub historical_context: Vec<CausalEvent>,
    pub request_type: String,
}

/// Response from V-JEPA Python server
#[derive(Debug, Deserialize)]
pub struct VJEPAResponse {
    pub latent_embedding: Option<Vec<f32>>,
    pub physical_abstraction: f64,
    pub rotor_stress: f64,
    pub bearing_condition: f64,
    pub confidence: f64,
    pub damping_prediction: f64,
    pub reasoning_trace: String,
    pub causal_events: Vec<CausalEventResponse>,
}

#[derive(Debug, Deserialize)]
pub struct CausalEventResponse {
    pub event_type: String,
    pub confidence: f64,
}

impl VJEPABridge {
    /// Create a new V-JEPA bridge
    pub fn new(endpoint: &str) -> Self {
        let client = reqwest::Client::builder()
            .timeout(Duration::from_millis(500))
            .build()
            .expect("Failed to create HTTP client");

        Self {
            endpoint: endpoint.to_string(),
            client,
            fallback_enabled: true,
        }
    }

    /// Process sensor readings through V-JEPA
    pub async fn process(&self, readings: &[SensorReading], context: &[CausalEvent]) -> Result<VibrationMeaningVector> {
        let request = VJEPARequest {
            sensor_readings: readings.to_vec(),
            historical_context: context.to_vec(),
            request_type: "encode_and_predict".to_string(),
        };

        // Try Python V-JEPA server first
        match self.call_python_vjepa(&request).await {
            Ok(response) => self.response_to_meaning(response),
            Err(e) => {
                if self.fallback_enabled {
                    tracing::warn!("V-JEPA Python unavailable, using fallback: {}", e);
                    self.fallback_inference(readings)
                } else {
                    Err(e)
                }
            }
        }
    }

    /// Call the Python V-JEPA inference server
    async fn call_python_vjepa(&self, request: &VJEPARequest) -> Result<VJEPAResponse> {
        let response = self.client
            .post(&self.endpoint)
            .json(request)
            .send()
            .await
            .context("Failed to connect to V-JEPA Python server")?;

        if !response.status().is_success() {
            anyhow::bail!("V-JEPA server error: {}", response.status());
        }

        let vjepa_response: VJEPAResponse = response
            .json()
            .await
            .context("Failed to parse V-JEPA response")?;

        Ok(vjepa_response)
    }

    /// Convert V-JEPA response to VibrationMeaningVector
    fn response_to_meaning(&self, response: VJEPAResponse) -> Result<VibrationMeaningVector> {
        let mut meaning = VibrationMeaningVector::new();
        
        meaning.latent_embedding = response.latent_embedding;
        meaning.physical_abstraction = response.physical_abstraction;
        meaning.rotor_stress = response.rotor_stress;
        meaning.bearing_condition = response.bearing_condition;
        meaning.confidence = response.confidence;
        
        // Clamp damping prediction to MAX_DELTA_HZ
        meaning.damping_prediction = response.damping_prediction.clamp(-MAX_DELTA_HZ, MAX_DELTA_HZ);
        meaning.reasoning_trace = response.reasoning_trace;

        // Convert causal events
        for event_resp in response.causal_events {
            let event_type = match event_resp.event_type.as_str() {
                "vibration_start" => CausalEventType::VibrationStart,
                "vibration_peak" => CausalEventType::VibrationPeak,
                "vibration_end" => CausalEventType::VibrationEnd,
                "resonance_detected" => CausalEventType::ResonanceDetected,
                "damping_applied" => CausalEventType::DampingApplied,
                "stabilization_achieved" => CausalEventType::StabilizationAchieved,
                _ => continue,
            };
            let mut event = CausalEvent::new(event_type, 0.0, 0.0);
            event.confidence = event_resp.confidence;
            meaning.add_event(event);
        }

        Ok(meaning)
    }

    /// Fallback heuristic inference when Python unavailable
    fn fallback_inference(&self, readings: &[SensorReading]) -> Result<VibrationMeaningVector> {
        let mut meaning = VibrationMeaningVector::new();
        
        if readings.is_empty() {
            meaning.confidence = 0.0;
            meaning.reasoning_trace = "No sensor data available".to_string();
            return Ok(meaning);
        }

        // Calculate averages
        let avg_freq: f64 = readings.iter().map(|r| r.frequency_hz).sum::<f64>() / readings.len() as f64;
        let avg_amp: f64 = readings.iter().map(|r| r.amplitude).sum::<f64>() / readings.len() as f64;
        let avg_temp: f64 = readings.iter().map(|r| r.temperature_c).sum::<f64>() / readings.len() as f64;

        // Simple physical model
        // Stress increases with amplitude deviation from expected
        meaning.rotor_stress = (avg_amp - 0.05).max(0.0) / 0.15; // Normalize to 0-1
        meaning.rotor_stress = meaning.rotor_stress.min(1.0);

        // Physical abstraction based on temperature
        meaning.physical_abstraction = if avg_temp > 70.0 {
            0.8 // High thermal stress
        } else if avg_temp > 50.0 {
            0.4 // Moderate
        } else {
            0.1 // Normal
        };

        // Bearing condition: amplitude * temperature correlation
        meaning.bearing_condition = (meaning.rotor_stress * meaning.physical_abstraction).min(1.0);

        // Confidence based on reading count and consistency
        let freq_variance: f64 = readings.iter()
            .map(|r| (r.frequency_hz - avg_freq).powi(2))
            .sum::<f64>() / readings.len() as f64;
        
        // Lower variance = higher confidence
        meaning.confidence = (1.0 - (freq_variance / 100.0).min(0.5)).max(0.5);
        if readings.len() >= 10 {
            meaning.confidence = (meaning.confidence + 0.2).min(1.0);
        }

        // Damping prediction: proportional to stress, clamped
        let raw_damping = meaning.rotor_stress * 8.0; // Max theoretical 8Hz
        meaning.damping_prediction = raw_damping.clamp(-MAX_DELTA_HZ, MAX_DELTA_HZ);

        // Add causal event
        if avg_amp > 0.15 {
            meaning.add_event(CausalEvent::new(
                CausalEventType::VibrationStart,
                avg_freq,
                avg_amp,
            ).with_confidence(meaning.confidence));
        }

        meaning.reasoning_trace = format!(
            "[FALLBACK] Freq: {:.1}Hz, Amp: {:.3}, Temp: {:.1}°C. \
             Stress: {:.2}, Physical: {:.2}. Using heuristic model.",
            avg_freq, avg_amp, avg_temp,
            meaning.rotor_stress, meaning.physical_abstraction
        );

        Ok(meaning)
    }

    /// Set fallback mode
    pub fn set_fallback(&mut self, enabled: bool) {
        self.fallback_enabled = enabled;
    }

    /// Health check
    pub async fn health(&self) -> bool {
        match self.client.get(&format!("{}/health", self.endpoint)).send().await {
            Ok(resp) => resp.status().is_success(),
            Err(_) => false,
        }
    }
}

impl Default for VJEPABridge {
    fn default() -> Self {
        Self::new("http://127.0.0.1:8765/vjepa")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_fallback_inference() {
        let bridge = VJEPABridge::new("http://invalid:9999/");
        let readings = vec![
            SensorReading {
                timestamp: chrono::Utc::now(),
                frequency_hz: 1000.0,
                amplitude: 0.10,
                temperature_c: 45.0,
                sensor_id: "test".to_string(),
            },
        ];

        let meaning = bridge.fallback_inference(&readings).unwrap();
        assert!(meaning.confidence > 0.0);
        assert!(meaning.damping_prediction <= MAX_DELTA_HZ);
    }
}
