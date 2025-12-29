//! Redis/Motia Client
//! 
//! Pub/Sub interface for V-JEPA semantic channels.

use crate::types::*;
use crate::channels;
use redis::{AsyncCommands, Client};
use anyhow::Result;
use std::sync::Arc;
use tokio::sync::RwLock;

/// Motia Brain client for Redis pub/sub
pub struct MotiaClient {
    client: Client,
    connection: Arc<RwLock<Option<redis::aio::MultiplexedConnection>>>,
}

impl MotiaClient {
    /// Create a new Motia client
    pub async fn new(redis_url: &str) -> Result<Self> {
        let client = Client::open(redis_url)?;
        let conn = client.get_multiplexed_async_connection().await?;
        
        Ok(Self {
            client,
            connection: Arc::new(RwLock::new(Some(conn))),
        })
    }

    /// Get connection, reconnecting if needed
    async fn get_conn(&self) -> Result<redis::aio::MultiplexedConnection> {
        let mut lock = self.connection.write().await;
        if lock.is_none() {
            *lock = Some(self.client.get_multiplexed_async_connection().await?);
        }
        Ok(lock.clone().unwrap())
    }

    /// Publish a vibration meaning vector
    pub async fn publish_meaning(&self, meaning: &VibrationMeaningVector) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let json = serde_json::to_string(meaning)?;
        conn.publish::<_, _, ()>(channels::LATENT_MEANING_VECTORS, json).await?;
        Ok(())
    }

    /// Publish a causal event
    pub async fn publish_causal_event(&self, event: &CausalEvent) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let json = serde_json::to_string(event)?;
        conn.publish::<_, _, ()>(channels::VIBRATION_CAUSAL_CHAIN, json).await?;
        Ok(())
    }

    /// Publish confidence stabilization update
    pub async fn publish_confidence(&self, confidence: f64, is_blue: bool) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let payload = serde_json::json!({
            "confidence": confidence,
            "stable": is_blue,
            "color": if is_blue { "blue" } else { "red" },
            "timestamp": chrono::Utc::now()
        });
        conn.publish::<_, _, ()>(channels::CONFIDENCE_STABILIZATION, payload.to_string()).await?;
        Ok(())
    }

    /// Publish physical abstraction
    pub async fn publish_physical_abstraction(&self, abstraction: f64, rotor_stress: f64, bearing: f64) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let payload = serde_json::json!({
            "physical_abstraction": abstraction,
            "rotor_stress": rotor_stress,
            "bearing_condition": bearing,
            "timestamp": chrono::Utc::now()
        });
        conn.publish::<_, _, ()>(channels::PHYSICAL_ABSTRACTIONS, payload.to_string()).await?;
        Ok(())
    }

    /// Publish damping command
    pub async fn publish_damping_command(&self, command: &DampingCommand) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let json = serde_json::to_string(command)?;
        conn.publish::<_, _, ()>(channels::DAMPING_COMMANDS, json).await?;
        Ok(())
    }

    /// Publish Oracle verdict
    pub async fn publish_oracle_verdict(&self, verdict: &OracleVerdict) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let json = serde_json::to_string(verdict)?;
        conn.publish::<_, _, ()>(channels::ORACLE_VERDICTS, json).await?;
        Ok(())
    }

    /// Publish heartbeat
    pub async fn publish_heartbeat(&self, heartbeat: &GuardianHeartbeat) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let json = serde_json::to_string(heartbeat)?;
        conn.publish::<_, _, ()>(channels::GUARDIAN_HEARTBEAT, json).await?;
        Ok(())
    }

    /// Store meaning vector with TTL for history
    pub async fn store_meaning(&self, meaning: &VibrationMeaningVector, ttl_seconds: u64) -> Result<()> {
        let mut conn = self.get_conn().await?;
        let key = format!("meaning:{}", meaning.id);
        let json = serde_json::to_string(meaning)?;
        conn.set_ex::<_, _, ()>(&key, json, ttl_seconds).await?;
        Ok(())
    }

    /// Get stored meaning vector
    pub async fn get_meaning(&self, id: &str) -> Result<Option<VibrationMeaningVector>> {
        let mut conn = self.get_conn().await?;
        let key = format!("meaning:{}", id);
        let result: Option<String> = conn.get(&key).await?;
        match result {
            Some(json) => Ok(Some(serde_json::from_str(&json)?)),
            None => Ok(None),
        }
    }

    /// Increment damping cycle counter
    pub async fn incr_damping_cycles(&self) -> Result<u64> {
        let mut conn = self.get_conn().await?;
        let count: u64 = conn.incr("guardian:damping_cycles", 1).await?;
        Ok(count)
    }

    /// Get damping cycle count
    pub async fn get_damping_cycles(&self) -> Result<u64> {
        let mut conn = self.get_conn().await?;
        let count: u64 = conn.get("guardian:damping_cycles").await.unwrap_or(0);
        Ok(count)
    }

    /// Health check
    pub async fn ping(&self) -> Result<bool> {
        let mut conn = self.get_conn().await?;
        let result: String = redis::cmd("PING").query_async(&mut conn).await?;
        Ok(result == "PONG")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn test_motia_ping() {
        // This test requires Redis to be running
        if let Ok(client) = MotiaClient::new("redis://127.0.0.1/").await {
            assert!(client.ping().await.unwrap_or(false));
        }
    }
}
