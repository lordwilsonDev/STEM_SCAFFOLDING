#!/usr/bin/env python3
"""
Spawn Tax Calculator - Measure Actual Process Spawn Overhead

This is THE critical measurement for understanding why isolation mode
scores 7.8/10. On macOS, Python process spawn is ~200ms.
"""

import time
import subprocess
import statistics
import os
import sys
import psutil
from dataclasses import dataclass
from typing import List, Tuple
import logging

logger = logging.getLogger(__name__)


@dataclass
class SpawnTaxMeasurement:
    """Complete spawn tax measurement with breakdown"""
    baseline_latency_ms: float  # Time to spawn minimal process
    worker_latency_ms: float    # Time to spawn actual worker
    fork_overhead_ms: float     # fork() system call time
    exec_overhead_ms: float     # exec() system call time
    import_overhead_ms: float   # Python import time
    memory_overhead_mb: float   # Memory allocation overhead
    total_tax_ms: float         # Total spawn tax
    sustainable_rate_per_sec: float  # Maximum sustainable spawn rate
    
    def __str__(self):
        return f"""
Spawn Tax Measurement:
  Baseline (minimal):  {self.baseline_latency_ms:6.2f}ms
  Python Worker:       {self.worker_latency_ms:6.2f}ms
  Fork Overhead:       {self.fork_overhead_ms:6.2f}ms
  Exec Overhead:       {self.exec_overhead_ms:6.2f}ms
  Import Overhead:     {self.import_overhead_ms:6.2f}ms
  Memory Overhead:     {self.memory_overhead_mb:6.2f}MB
  ─────────────────────────────────────────
  TOTAL SPAWN TAX:     {self.total_tax_ms:6.2f}ms
  Sustainable Rate:    {self.sustainable_rate_per_sec:6.2f}/sec
"""


class SpawnTaxCalculator:
    """Measures and analyzes process spawn overhead"""
    
    def __init__(self):
        self.measurements: List[SpawnTaxMeasurement] = []
        
    def measure_baseline_spawn(self, iterations: int = 10) -> float:
        """Measure baseline spawn time for minimal process"""
        latencies = []
        
        for _ in range(iterations):
            start = time.perf_counter()
            proc = subprocess.Popen(
                ["true"],  # Minimal process that does nothing
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            proc.wait()
            latencies.append((time.perf_counter() - start) * 1000)  # ms
        
        return statistics.median(latencies)
    
    def measure_python_spawn_simple(
        self,
        script: str = "print('hello')",
        iterations: int = 5
    ) -> float:
        """Simple measurement of Python process spawn"""
        latencies = []
        
        for _ in range(iterations):
            start = time.perf_counter()
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            proc.wait()
            latencies.append((time.perf_counter() - start) * 1000)  # ms
        
        return statistics.median(latencies)
    
    def measure_python_with_imports(
        self,
        imports: List[str] = ["asyncio", "psutil", "sqlite3"],
        iterations: int = 5
    ) -> float:
        """Measure Python spawn with common imports"""
        import_script = "; ".join([f"import {imp}" for imp in imports])
        
        latencies = []
        for _ in range(iterations):
            start = time.perf_counter()
            proc = subprocess.Popen(
                [sys.executable, "-c", import_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            proc.wait()
            latencies.append((time.perf_counter() - start) * 1000)  # ms
        
        return statistics.median(latencies)
    
    def measure_worker_spawn_tax(
        self,
        worker_script: str = None
    ) -> SpawnTaxMeasurement:
        """Complete spawn tax measurement for actual worker"""
        
        if worker_script is None:
            # Default worker script with typical imports
            worker_script = """
import asyncio
import psutil
import time
print("worker ready")
"""
        
        # 1. Baseline spawn (minimal process)
        logger.info("Measuring baseline spawn...")
        baseline = self.measure_baseline_spawn()
        
        # 2. Python spawn (no imports)
        logger.info("Measuring Python spawn...")
        python_simple = self.measure_python_spawn_simple()
        
        # 3. Python with imports
        logger.info("Measuring Python with imports...")
        python_imports = self.measure_python_with_imports()
        
        # 4. Full worker spawn
        logger.info("Measuring full worker spawn...")
        worker_latencies = []
        memory_measurements = []
        
        for _ in range(5):
            mem_before = psutil.virtual_memory().used
            
            start = time.perf_counter()
            proc = subprocess.Popen(
                [sys.executable, "-c", worker_script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            
            # Let process initialize
            time.sleep(0.05)
            
            # Get process memory if still running
            try:
                worker_proc = psutil.Process(proc.pid)
                memory_mb = worker_proc.memory_info().rss / (1024 * 1024)
                memory_measurements.append(memory_mb)
            except psutil.NoSuchProcess:
                memory_measurements.append(0.0)
            
            proc.wait()
            worker_latencies.append((time.perf_counter() - start) * 1000)
        
        worker_latency = statistics.median(worker_latencies)
        memory_mb = statistics.median(memory_measurements) if memory_measurements else 30.0
        
        # 5. Breakdown estimation
        # Fork overhead ≈ baseline (minimal syscall overhead)
        fork_overhead_ms = baseline
        
        # Exec overhead ≈ python_simple - baseline (load interpreter)
        exec_overhead_ms = python_simple - baseline
        
        # Import overhead ≈ python_imports - python_simple
        import_overhead_ms = python_imports - python_simple
        
        # 6. Sustainable rate calculation
        cpu_cores = psutil.cpu_count()
        available_memory_gb = psutil.virtual_memory().available / (1024**3)
        
        # Empirical formula
        memory_per_worker_gb = memory_mb / 1024
        sustainable_by_cpu = cpu_cores * 2  # Can handle 2 spawns per core per second
        sustainable_by_memory = available_memory_gb / memory_per_worker_gb if memory_per_worker_gb > 0 else 100
        
        # Limited by spawn latency
        sustainable_by_latency = 1000 / worker_latency  # spawns per second
        
        sustainable_rate = min(sustainable_by_cpu, sustainable_by_memory, sustainable_by_latency, 10)
        
        measurement = SpawnTaxMeasurement(
            baseline_latency_ms=baseline,
            worker_latency_ms=worker_latency,
            fork_overhead_ms=fork_overhead_ms,
            exec_overhead_ms=exec_overhead_ms,
            import_overhead_ms=import_overhead_ms,
            memory_overhead_mb=memory_mb,
            total_tax_ms=worker_latency,
            sustainable_rate_per_sec=sustainable_rate
        )
        
        self.measurements.append(measurement)
        return measurement
    
    def generate_spawn_policy(
        self,
        target_tasks_per_second: float,
        avg_task_duration: float = 2.0
    ) -> dict:
        """Generate optimal spawn policy for target throughput"""
        if not self.measurements:
            logger.info("No measurements yet, running default measurement...")
            self.measure_worker_spawn_tax()
        
        latest = self.measurements[-1]
        
        # Calculate cost of each mode
        isolation_spawn_cost = latest.total_tax_ms / 1000  # Convert to seconds
        
        # Isolation mode: spawn + task + terminate
        isolation_total_time = isolation_spawn_cost + avg_task_duration
        isolation_throughput = 1 / isolation_total_time
        
        # Pooling mode: task only (spawn amortized over many tasks)
        # Assume 100 tasks per worker before recycling
        tasks_per_worker = 100
        pooling_amortized_spawn = isolation_spawn_cost / tasks_per_worker
        pooling_total_time = avg_task_duration + pooling_amortized_spawn
        pooling_throughput = 1 / pooling_total_time
        
        # Determine workers needed
        workers_for_isolation = int(target_tasks_per_second * isolation_total_time) + 1
        workers_for_pooling = int(target_tasks_per_second * pooling_total_time) + 1
        
        # Speedup calculation
        speedup = isolation_total_time / pooling_total_time
        
        # Recommendation
        if latest.total_tax_ms > 100:  # Over spawn tax budget
            recommendation = "POOLING"
            reason = f"Spawn tax ({latest.total_tax_ms:.1f}ms) exceeds budget (100ms). Pooling reduces effective cost to {pooling_amortized_spawn*1000:.1f}ms/task"
        elif speedup > 1.2:  # 20% improvement
            recommendation = "POOLING"
            reason = f"Pooling provides {speedup:.2f}x speedup ({speedup-1:.1%} improvement)"
        else:
            recommendation = "ISOLATION"
            reason = f"Spawn tax low enough ({latest.total_tax_ms:.1f}ms), isolation acceptable"
        
        return {
            "recommendation": recommendation,
            "reason": reason,
            "isolation": {
                "spawn_cost_ms": latest.total_tax_ms,
                "total_time_per_task_s": isolation_total_time,
                "max_throughput_per_worker": isolation_throughput,
                "workers_needed": workers_for_isolation
            },
            "pooling": {
                "amortized_spawn_cost_ms": pooling_amortized_spawn * 1000,
                "total_time_per_task_s": pooling_total_time,
                "max_throughput_per_worker": pooling_throughput,
                "workers_needed": workers_for_pooling
            },
            "speedup": speedup,
            "spawn_tax_budget_ms": 100.0,
            "actual_spawn_tax_ms": latest.total_tax_ms
        }


if __name__ == "__main__":
    import json
    logging.basicConfig(level=logging.INFO)
    
    print("=" * 80)
    print("SPAWN TAX CALCULATOR - MEASURING PROCESS OVERHEAD")
    print("=" * 80)
    print()
    
    calculator = SpawnTaxCalculator()
    
    print("📊 Running measurements (this will take ~10 seconds)...")
    print()
    
    measurement = calculator.measure_worker_spawn_tax()
    
    print("✅ MEASUREMENT COMPLETE")
    print(measurement)
    
    print("\n" + "=" * 80)
    print("SPAWN POLICY RECOMMENDATION")
    print("=" * 80)
    
    policy = calculator.generate_spawn_policy(
        target_tasks_per_second=1.0,
        avg_task_duration=2.0
    )
    
    print(json.dumps(policy, indent=2))
    
    print()
    if policy["recommendation"] == "POOLING":
        print("🔄 RECOMMENDATION: Switch to POOLING mode")
        print(f"   Reason: {policy['reason']}")
        print(f"   Expected improvement: {(policy['speedup']-1)*100:.1f}%")
    else:
        print("✅ RECOMMENDATION: Continue with ISOLATION mode")
        print(f"   Reason: {policy['reason']}")

