//! =============================================================================
//! Redis Vector Database Integration
//! =============================================================================
//! 
//! Stores signed latent vectors in Redis with HNSW indexing.
//! Supports similarity search for fault detection and anomaly retrieval.
//! 
//! Schema:
//!   - id: UUID
//!   - timestamp: Unix epoch
//!   - sensor_id: String
//!   - vector: Binary blob (1024 x f16)
//!   - signature: Binary blob
//!   - metadata: JSON
//! 
//! Index: HNSW on vector field with L2 distance
//! =============================================================================

use anyhow::{anyhow, Result};
use redis::{AsyncCommands, Client, aio::ConnectionManager};
use serde::{Serialize, Deserialize};
use uuid::Uuid;
use chrono::{DateTime, Utc};
use crate::secure_enclave::SignedLatent;

/// Redis vector database client
pub struct VectorStore {
    client: Client,
    connection: Option<ConnectionManager>,
    index_name: String,
}

/// Search result from vector similarity query
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SimilarityResult {
    pub id: Uuid,
    pub distance: f32,
    pub timestamp: DateTime<Utc>,
    pub sensor_id: String,
}

/// Metadata stored alongside vectors
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VectorMetadata {
    pub machine_id: String,
    pub rpm: f32,
    pub load_percent: f32,
    pub temperature_c: f32,
    pub fault_label: Option<String>,
}

impl VectorStore {
    /// Create new vector store connection
    pub async fn new(redis_url: &str) -> Result<Self> {
        let client = Client::open(redis_url)?;
        let connection = ConnectionManager::new(client.clone()).await?;
        
        let mut store = Self {
            client,
            connection: Some(connection),
            index_name: "latent_vectors".to_string(),
        };
        
        // Ensure index exists
        store.ensure_index().await?;
        
        Ok(store)
    }
    
    /// Get connection manager
    fn conn(&mut self) -> Result<&mut ConnectionManager> {
        self.connection.as_mut().ok_or_else(|| anyhow!("No connection"))
    }
    
    /// Ensure the vector index exists
    async fn ensure_index(&mut self) -> Result<()> {
        let conn = self.conn()?;
        
        // Check if index exists
        let exists: redis::RedisResult<Vec<String>> = redis::cmd("FT._LIST")
            .query_async(conn)
            .await;
        
        if let Ok(indices) = exists {
            if indices.contains(&self.index_name) {
                tracing::info!("Vector index '{}' already exists", self.index_name);
                return Ok(());
            }
        }
        
        // Create index with HNSW algorithm
        // Note: This requires RediSearch module
        let create_result: redis::RedisResult<String> = redis::cmd("FT.CREATE")
            .arg(&self.index_name)
            .arg("ON")
            .arg("HASH")
            .arg("PREFIX")
            .arg("1")
            .arg("latent:")
            .arg("SCHEMA")
            // Scalar fields
            .arg("timestamp")
            .arg("NUMERIC")
            .arg("SORTABLE")
            .arg("sensor_id")
            .arg("TEXT")
            .arg("machine_id")
            .arg("TEXT")
            // Vector field with HNSW
            .arg("vector")
            .arg("VECTOR")
            .arg("HNSW")
            .arg("6")  // Number of parameters
            .arg("TYPE")
            .arg("FLOAT16")
            .arg("DIM")
            .arg("1024")
            .arg("DISTANCE_METRIC")
            .arg("L2")
            .query_async(conn)
            .await;
        
        match create_result {
            Ok(_) => {
                tracing::info!("Created vector index '{}'", self.index_name);
            }
            Err(e) => {
                // Index might already exist or RediSearch not installed
                tracing::warn!("Could not create index: {}. Continuing without vector search.", e);
            }
        }
        
        Ok(())
    }
    
    /// Store a signed latent vector
    pub async fn store_latent(
        &mut self,
        signed: &SignedLatent,
        metadata: Option<VectorMetadata>,
    ) -> Result<()> {
        let conn = self.conn()?;
        
        let key = format!("latent:{}", signed.id);
        
        // Prepare fields
        let mut fields: Vec<(&str, Vec<u8>)> = vec![
            ("id", signed.id.to_string().into_bytes()),
            ("timestamp", signed.timestamp.timestamp().to_string().into_bytes()),
            ("sensor_id", signed.sensor_id.clone().into_bytes()),
            ("vector", signed.vector.clone()),
            ("hash", signed.hash.clone()),
            ("signature", signed.signature.clone()),
            ("public_key", signed.public_key.clone()),
        ];
        
        // Add metadata if provided
        if let Some(meta) = metadata {
            fields.push(("metadata", serde_json::to_vec(&meta)?));
            fields.push(("machine_id", meta.machine_id.into_bytes()));
        }
        
        // Store as hash
        for (field, value) in fields {
            let _: () = conn.hset(&key, field, value).await?;
        }
        
        // Set expiry (optional, for data retention)
        let _: () = conn.expire(&key, 86400 * 30).await?; // 30 days
        
        tracing::debug!("Stored latent vector: {}", signed.id);
        
        Ok(())
    }
    
    /// Retrieve a signed latent by ID
    pub async fn get_latent(&mut self, id: Uuid) -> Result<Option<SignedLatent>> {
        let conn = self.conn()?;
        
        let key = format!("latent:{}", id);
        
        let result: redis::RedisResult<std::collections::HashMap<String, Vec<u8>>> = 
            conn.hgetall(&key).await;
        
        match result {
            Ok(data) if !data.is_empty() => {
                // Reconstruct SignedLatent
                let id = Uuid::parse_str(
                    &String::from_utf8_lossy(data.get("id").unwrap_or(&vec![]))
                )?;
                
                let timestamp_str = String::from_utf8_lossy(
                    data.get("timestamp").unwrap_or(&vec![])
                );
                let timestamp_secs: i64 = timestamp_str.parse()?;
                let timestamp = DateTime::from_timestamp(timestamp_secs, 0)
                    .ok_or_else(|| anyhow!("Invalid timestamp"))?;
                
                Ok(Some(SignedLatent {
                    id,
                    timestamp,
                    sensor_id: String::from_utf8_lossy(
                        data.get("sensor_id").unwrap_or(&vec![])
                    ).to_string(),
                    vector: data.get("vector").cloned().unwrap_or_default(),
                    hash: data.get("hash").cloned().unwrap_or_default(),
                    signature: data.get("signature").cloned().unwrap_or_default(),
                    public_key: data.get("public_key").cloned().unwrap_or_default(),
                }))
            }
            _ => Ok(None),
        }
    }
    
    /// Find K nearest neighbors to a query vector
    pub async fn find_similar(
        &mut self,
        query_vector: &[u8],
        k: usize,
    ) -> Result<Vec<SimilarityResult>> {
        let conn = self.conn()?;
        
        // Build KNN query
        // FT.SEARCH idx "*=>[KNN 5 @vector $blob]" PARAMS 2 blob <binary> DIALECT 2
        let query = format!("*=>[KNN {} @vector $blob]", k);
        
        let result: redis::RedisResult<redis::Value> = redis::cmd("FT.SEARCH")
            .arg(&self.index_name)
            .arg(&query)
            .arg("PARAMS")
            .arg("2")
            .arg("blob")
            .arg(query_vector)
            .arg("DIALECT")
            .arg("2")
            .arg("RETURN")
            .arg("4")
            .arg("id")
            .arg("timestamp")
            .arg("sensor_id")
            .arg("__vector_score")
            .query_async(conn)
            .await;
        
        match result {
            Ok(redis::Value::Bulk(items)) => {
                let mut results = Vec::new();
                
                // Parse Redis response
                // Format: [count, key1, [field1, val1, ...], key2, ...]
                for i in (1..items.len()).step_by(2) {
                    if let redis::Value::Bulk(fields) = &items[i + 1] {
                        let mut id = Uuid::nil();
                        let mut distance = 0.0f32;
                        let mut timestamp = Utc::now();
                        let mut sensor_id = String::new();
                        
                        for j in (0..fields.len()).step_by(2) {
                            let key = match &fields[j] {
                                redis::Value::Data(d) => String::from_utf8_lossy(d).to_string(),
                                _ => continue,
                            };
                            
                            let value = match &fields[j + 1] {
                                redis::Value::Data(d) => d.clone(),
                                _ => continue,
                            };
                            
                            match key.as_str() {
                                "id" => id = Uuid::parse_str(&String::from_utf8_lossy(&value))?,
                                "__vector_score" => {
                                    distance = String::from_utf8_lossy(&value).parse()?;
                                }
                                "timestamp" => {
                                    let ts: i64 = String::from_utf8_lossy(&value).parse()?;
                                    timestamp = DateTime::from_timestamp(ts, 0).unwrap_or(Utc::now());
                                }
                                "sensor_id" => sensor_id = String::from_utf8_lossy(&value).to_string(),
                                _ => {}
                            }
                        }
                        
                        results.push(SimilarityResult {
                            id,
                            distance,
                            timestamp,
                            sensor_id,
                        });
                    }
                }
                
                Ok(results)
            }
            Ok(_) => Ok(vec![]),
            Err(e) => {
                tracing::warn!("Vector search failed: {}. RediSearch might not be installed.", e);
                Ok(vec![])
            }
        }
    }
    
    /// Get statistics about stored vectors
    pub async fn get_stats(&mut self) -> Result<VectorStoreStats> {
        let conn = self.conn()?;
        
        // Count keys
        let count: redis::RedisResult<i64> = redis::cmd("DBSIZE")
            .query_async(conn)
            .await;
        
        Ok(VectorStoreStats {
            total_vectors: count.unwrap_or(0) as u64,
            index_name: self.index_name.clone(),
        })
    }
}

/// Statistics about the vector store
#[derive(Debug, Clone, Serialize)]
pub struct VectorStoreStats {
    pub total_vectors: u64,
    pub index_name: String,
}

#[cfg(test)]
mod tests {
    use super::*;
    
    #[tokio::test]
    #[ignore = "Requires Redis"]
    async fn test_vector_store() {
        let mut store = VectorStore::new("redis://127.0.0.1/").await.unwrap();
        
        let signed = SignedLatent {
            id: Uuid::new_v4(),
            timestamp: Utc::now(),
            sensor_id: "test_sensor".to_string(),
            vector: vec![0u8; 2048],
            hash: vec![0u8; 32],
            signature: vec![0u8; 32],
            public_key: vec![0u8; 65],
        };
        
        store.store_latent(&signed, None).await.unwrap();
        
        let retrieved = store.get_latent(signed.id).await.unwrap();
        assert!(retrieved.is_some());
    }
}
