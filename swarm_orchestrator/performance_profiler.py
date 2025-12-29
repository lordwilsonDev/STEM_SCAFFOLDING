#!/usr/bin/env python3
"""
Advanced Performance Profiler
Identifies bottlenecks and optimization opportunities
"""

import time
import psutil
import json
from typing import Dict, List
from dataclasses import dataclass, asdict
from pathlib import Path

@dataclass
class PerformanceMetric:
    """Single performance measurement"""
    metric_name: str
    value: float
    unit: str
    timestamp: float
    context: Dict = None

class PerformanceProfiler:
    """
    Advanced profiling for sovereignty optimization.
    
    Identifies:
    - Worker spawn latency breakdown
    - Memory allocation patterns
    - CPU hotspots
    - I/O bottlenecks
    """
    
    def __init__(self, output_file="data/performance_profile.json"):
        self.metrics: List[PerformanceMetric] = []
        self.output_file = output_file
        self.start_time = time.time()
        
    def measure_spawn_overhead(self, iterations=10) -> Dict:
        """
        Detailed spawn tax breakdown.
        
        Measures:
        - Fork time
        - Exec time
        - Import time
        - Total overhead
        """
        from spawn_tax_calculator import SpawnTaxCalculator
        
        calculator = SpawnTaxCalculator()
        measurements = []
        
        print(f"🔬 Profiling worker spawn ({iterations} iterations)...")
        
        for i in range(iterations):
            measurement = calculator.measure_worker_spawn_tax()
            measurements.append(measurement)
            print(f"  Iteration {i+1}/{iterations}: {measurement.total_tax_ms:.2f}ms")
        
        # Statistical analysis
        total_times = [m.total_tax_ms for m in measurements]
        fork_times = [m.fork_overhead_ms for m in measurements]
        exec_times = [m.exec_overhead_ms for m in measurements]
        import_times = [m.import_overhead_ms for m in measurements]
        
        profile = {
            "total_ms": {
                "min": min(total_times),
                "max": max(total_times),
                "avg": sum(total_times) / len(total_times),
                "p50": sorted(total_times)[len(total_times)//2],
                "p95": sorted(total_times)[int(len(total_times)*0.95)],
                "p99": sorted(total_times)[int(len(total_times)*0.99)],
            },
            "breakdown": {
                "fork_avg_ms": sum(fork_times) / len(fork_times),
                "exec_avg_ms": sum(exec_times) / len(exec_times),
                "import_avg_ms": sum(import_times) / len(import_times),
            },
            "optimization_potential": {
                "worker_pool_savings_pct": ((max(total_times) - 2.0) / max(total_times)) * 100,
                "recommendation": "Use worker pool" if max(total_times) > 10 else "Spawn on demand acceptable"
            }
        }
        
        self.metrics.append(PerformanceMetric(
            metric_name="spawn_overhead_profile",
            value=profile["total_ms"]["avg"],
            unit="ms",
            timestamp=time.time(),
            context=profile
        ))
        
        return profile
    
    def measure_memory_footprint(self) -> Dict:
        """
        Memory usage breakdown by component.
        """
        print("🧠 Profiling memory footprint...")
        
        process = psutil.Process()
        mem_info = process.memory_info()
        mem_full = process.memory_full_info()
        
        profile = {
            "rss_mb": mem_info.rss / (1024**2),
            "vms_mb": mem_info.vms / (1024**2),
            "shared_mb": mem_full.shared / (1024**2) if hasattr(mem_full, 'shared') else 0,
            "uss_mb": mem_full.uss / (1024**2) if hasattr(mem_full, 'uss') else 0,
            "system_available_mb": psutil.virtual_memory().available / (1024**2),
            "percent": process.memory_percent(),
        }
        
        # Worker processes
        worker_memory = 0
        worker_count = 0
        for proc in psutil.process_iter(['name', 'cmdline', 'memory_info']):
            try:
                if proc.info['cmdline'] and 'worker' in ' '.join(proc.info['cmdline']).lower():
                    worker_memory += proc.info['memory_info'].rss
                    worker_count += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        profile["workers"] = {
            "count": worker_count,
            "total_mb": worker_memory / (1024**2),
            "avg_mb_per_worker": (worker_memory / worker_count / (1024**2)) if worker_count > 0 else 0
        }
        
        self.metrics.append(PerformanceMetric(
            metric_name="memory_footprint",
            value=profile["rss_mb"],
            unit="MB",
            timestamp=time.time(),
            context=profile
        ))
        
        return profile
    
    def measure_cpu_utilization(self, duration=5.0) -> Dict:
        """
        CPU usage over time with P-core detection.
        """
        print(f"⚡ Profiling CPU utilization ({duration}s)...")
        
        samples = []
        interval = 0.5
        iterations = int(duration / interval)
        
        for i in range(iterations):
            cpu_percent = psutil.cpu_percent(interval=interval, percpu=True)
            cpu_freq = psutil.cpu_freq(percpu=False)
            
            samples.append({
                "timestamp": time.time(),
                "cpu_percent_total": sum(cpu_percent) / len(cpu_percent),
                "cpu_percent_per_core": cpu_percent,
                "cpu_freq_mhz": cpu_freq.current if cpu_freq else 0,
            })
        
        # Analysis
        avg_utilization = sum(s["cpu_percent_total"] for s in samples) / len(samples)
        max_utilization = max(s["cpu_percent_total"] for s in samples)
        
        # Detect core usage pattern (P-cores tend to be cores 0-3 on M1)
        avg_per_core = [
            sum(s["cpu_percent_per_core"][i] for s in samples) / len(samples)
            for i in range(len(samples[0]["cpu_percent_per_core"]))
        ]
        
        profile = {
            "avg_utilization_pct": avg_utilization,
            "max_utilization_pct": max_utilization,
            "per_core_avg": avg_per_core,
            "p_core_usage_estimate": sum(avg_per_core[:4]) / 4,  # First 4 cores (heuristic)
            "e_core_usage_estimate": sum(avg_per_core[4:]) / max(1, len(avg_per_core)-4),
            "recommendation": "P-core affinity needed" if sum(avg_per_core[4:]) > sum(avg_per_core[:4]) else "P-core usage good"
        }
        
        self.metrics.append(PerformanceMetric(
            metric_name="cpu_utilization",
            value=avg_utilization,
            unit="%",
            timestamp=time.time(),
            context=profile
        ))
        
        return profile
    
    def generate_report(self) -> str:
        """Generate human-readable performance report"""
        report = []
        report.append("=" * 80)
        report.append("PERFORMANCE PROFILING REPORT")
        report.append("=" * 80)
        report.append("")
        
        for metric in self.metrics:
            report.append(f"📊 {metric.metric_name}")
            report.append(f"   Value: {metric.value:.2f} {metric.unit}")
            
            if metric.context:
                report.append("   Details:")
                for key, value in metric.context.items():
                    if isinstance(value, dict):
                        report.append(f"     {key}:")
                        for k, v in value.items():
                            if isinstance(v, float):
                                report.append(f"       {k}: {v:.2f}")
                            else:
                                report.append(f"       {k}: {v}")
                    elif isinstance(value, (int, float)):
                        report.append(f"     {key}: {value:.2f}")
                    else:
                        report.append(f"     {key}: {value}")
            
            report.append("")
        
        report.append("=" * 80)
        report.append(f"Profile Duration: {time.time() - self.start_time:.2f}s")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def save_results(self):
        """Save raw metrics to JSON"""
        data = {
            "timestamp": self.start_time,
            "duration_sec": time.time() - self.start_time,
            "metrics": [asdict(m) for m in self.metrics]
        }
        
        Path(self.output_file).parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.output_file, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"\n💾 Raw data saved to: {self.output_file}")


def main():
    """Run complete performance profile"""
    profiler = PerformanceProfiler()
    
    print("Starting comprehensive performance profile...\n")
    
    # Run all measurements
    spawn_profile = profiler.measure_spawn_overhead(iterations=10)
    memory_profile = profiler.measure_memory_footprint()
    cpu_profile = profiler.measure_cpu_utilization(duration=5.0)
    
    # Generate and display report
    report = profiler.generate_report()
    print("\n" + report)
    
    # Save raw data
    profiler.save_results()
    
    # Recommendations
    print("\n" + "🎯 OPTIMIZATION RECOMMENDATIONS")
    print("=" * 80)
    
    if spawn_profile["total_ms"]["avg"] > 50:
        print("⚠️  High spawn tax detected!")
        print(f"   Average: {spawn_profile['total_ms']['avg']:.2f}ms")
        print("   → Deploy worker pool to amortize cost")
    
    if memory_profile["percent"] > 70:
        print("⚠️  High memory usage!")
        print(f"   Usage: {memory_profile['percent']:.1f}%")
        print("   → Consider reducing worker pool size or task memory limits")
    
    if cpu_profile["e_core_usage_estimate"] > cpu_profile["p_core_usage_estimate"]:
        print("⚠️  Workers running on E-cores!")
        print("   → Deploy P-core affinity (os.setpriority)")
    
    print("\n✅ Profile complete")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "src")
    main()
