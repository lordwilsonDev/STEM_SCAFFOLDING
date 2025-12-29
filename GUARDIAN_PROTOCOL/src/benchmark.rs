//! Performance Benchmarking for Guardian Protocol
//!
//! Measures latency and throughput of the damping pipeline.

use std::time::{Duration, Instant};
use serde::{Serialize, Deserialize};

/// Benchmark results
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct BenchmarkResults {
    pub name: String,
    pub iterations: u64,
    pub total_time_us: u64,
    pub avg_latency_us: f64,
    pub min_latency_us: u64,
    pub max_latency_us: u64,
    pub p50_latency_us: u64,
    pub p95_latency_us: u64,
    pub p99_latency_us: u64,
    pub throughput_per_sec: f64,
}

/// Benchmark runner
pub struct BenchmarkRunner {
    name: String,
    latencies: Vec<u64>,
}

impl BenchmarkRunner {
    pub fn new(name: &str) -> Self {
        Self {
            name: name.to_string(),
            latencies: Vec::with_capacity(10000),
        }
    }

    /// Record a single operation's latency
    pub fn record<F, R>(&mut self, operation: F) -> R
    where
        F: FnOnce() -> R,
    {
        let start = Instant::now();
        let result = operation();
        let elapsed = start.elapsed().as_micros() as u64;
        self.latencies.push(elapsed);
        result
    }

    /// Run a benchmark with iterations
    pub fn run<F>(&mut self, iterations: u64, mut operation: F)
    where
        F: FnMut() -> (),
    {
        self.latencies.clear();
        self.latencies.reserve(iterations as usize);

        for _ in 0..iterations {
            let start = Instant::now();
            operation();
            let elapsed = start.elapsed().as_micros() as u64;
            self.latencies.push(elapsed);
        }
    }

    /// Get benchmark results
    pub fn results(&mut self) -> BenchmarkResults {
        if self.latencies.is_empty() {
            return BenchmarkResults {
                name: self.name.clone(),
                iterations: 0,
                total_time_us: 0,
                avg_latency_us: 0.0,
                min_latency_us: 0,
                max_latency_us: 0,
                p50_latency_us: 0,
                p95_latency_us: 0,
                p99_latency_us: 0,
                throughput_per_sec: 0.0,
            };
        }

        self.latencies.sort_unstable();
        let n = self.latencies.len();
        let total: u64 = self.latencies.iter().sum();
        let avg = total as f64 / n as f64;

        BenchmarkResults {
            name: self.name.clone(),
            iterations: n as u64,
            total_time_us: total,
            avg_latency_us: avg,
            min_latency_us: self.latencies[0],
            max_latency_us: self.latencies[n - 1],
            p50_latency_us: self.latencies[n / 2],
            p95_latency_us: self.latencies[(n as f64 * 0.95) as usize],
            p99_latency_us: self.latencies[(n as f64 * 0.99) as usize],
            throughput_per_sec: if total > 0 {
                n as f64 / (total as f64 / 1_000_000.0)
            } else {
                0.0
            },
        }
    }

    /// Print results to stdout
    pub fn print_results(&mut self) {
        let results = self.results();
        println!();
        println!("╔══════════════════════════════════════════════════════════════╗");
        println!("║  🏎️ Benchmark: {:44} ║", results.name);
        println!("╠══════════════════════════════════════════════════════════════╣");
        println!("║  Iterations:    {:>10}                                  ║", results.iterations);
        println!("║  Total time:    {:>10.2} ms                              ║", results.total_time_us as f64 / 1000.0);
        println!("╠══════════════════════════════════════════════════════════════╣");
        println!("║  Latency (μs):                                               ║");
        println!("║    Average:     {:>10.2}                                  ║", results.avg_latency_us);
        println!("║    Min:         {:>10}                                  ║", results.min_latency_us);
        println!("║    Max:         {:>10}                                  ║", results.max_latency_us);
        println!("║    P50:         {:>10}                                  ║", results.p50_latency_us);
        println!("║    P95:         {:>10}                                  ║", results.p95_latency_us);
        println!("║    P99:         {:>10}                                  ║", results.p99_latency_us);
        println!("╠══════════════════════════════════════════════════════════════╣");
        println!("║  Throughput:    {:>10.0} ops/sec                          ║", results.throughput_per_sec);
        println!("╚══════════════════════════════════════════════════════════════╝");
    }
}

/// Benchmark the damping calculation
pub fn benchmark_damping() {
    use crate::types::*;
    use crate::damping::DampingEngine;

    let mut runner = BenchmarkRunner::new("Damping Calculation");
    let mut engine = DampingEngine::new();

    // Create test meaning vector
    let mut meaning = VibrationMeaningVector::new();
    meaning.confidence = 0.92;
    meaning.rotor_stress = 0.65;
    meaning.physical_abstraction = 0.40;
    meaning.damping_prediction = 5.0;

    runner.run(10000, || {
        let _ = engine.calculate_damping(&meaning);
    });

    runner.print_results();
}

/// Benchmark Oracle127 validation
pub fn benchmark_oracle() {
    use crate::oracle::Oracle127;
    use crate::types::*;
    use chrono::Utc;
    use uuid::Uuid;

    let mut runner = BenchmarkRunner::new("Oracle127 Validation");
    let mut oracle = Oracle127::new();

    let command = DampingCommand {
        id: Uuid::new_v4(),
        timestamp: Utc::now(),
        delta_hz: 5.0,
        confidence: 0.92,
        source: DampingSource::VjepaLoveAgent,
        reasoning: "Test command".to_string(),
        approved_by_oracle: false,
    };

    runner.run(10000, || {
        let _ = oracle.validate(&command, Some(55.0));
    });

    runner.print_results();
}

/// Benchmark V-JEPA bridge (fallback mode)
pub fn benchmark_vjepa_fallback() {
    use crate::vjepa_bridge::VJEPABridge;
    use crate::types::*;
    use chrono::Utc;

    let mut runner = BenchmarkRunner::new("V-JEPA Fallback Inference");
    let bridge = VJEPABridge::new("http://invalid:9999/"); // Force fallback

    let readings: Vec<SensorReading> = (0..10)
        .map(|i| SensorReading {
            timestamp: Utc::now(),
            frequency_hz: 1000.0 + i as f64,
            amplitude: 0.10 + (i as f64 * 0.01),
            temperature_c: 50.0 + (i as f64 * 0.5),
            sensor_id: "test".to_string(),
        })
        .collect();

    // Run async benchmark synchronously
    let rt = tokio::runtime::Runtime::new().unwrap();
    runner.run(1000, || {
        rt.block_on(async {
            let _ = bridge.process(&readings, &[]).await;
        });
    });

    runner.print_results();
}

/// Run all benchmarks
pub fn run_all_benchmarks() {
    println!();
    println!("╔══════════════════════════════════════════════════════════════╗");
    println!("║  🏎️ Guardian Protocol Performance Benchmarks                  ║");
    println!("║  Target: Sub-millisecond latency                             ║");
    println!("╚══════════════════════════════════════════════════════════════╝");

    benchmark_damping();
    benchmark_oracle();
    // benchmark_vjepa_fallback(); // Async, run separately

    println!();
    println!("✅ All benchmarks complete!");
    println!("   Target: <1000μs per operation for real-time control");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_benchmark_runner() {
        let mut runner = BenchmarkRunner::new("Test");
        runner.run(100, || {
            // Simple operation
            let _ = 1 + 1;
        });
        let results = runner.results();
        assert_eq!(results.iterations, 100);
        assert!(results.avg_latency_us >= 0.0);
    }
}
