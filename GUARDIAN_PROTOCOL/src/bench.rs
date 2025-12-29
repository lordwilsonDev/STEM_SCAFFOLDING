//! Guardian Benchmark Binary
//!
//! Runs performance benchmarks for the Guardian Protocol.

use guardian::benchmark;

fn main() {
    println!();
    println!("╔══════════════════════════════════════════════════════════════╗");
    println!("║  🏎️ Guardian Protocol Performance Benchmarks                  ║");
    println!("║  Target: Sub-millisecond latency for real-time control       ║");
    println!("╚══════════════════════════════════════════════════════════════╝");
    println!();

    benchmark::run_all_benchmarks();
}
