#!/usr/bin/env python3
"""
FloodTestValidator - Correct Parallel Execution Math

Fixes "Assertion Drift" - the flood test was assuming serial execution
when the system runs in parallel batches.
"""

import math


class FloodTestValidator:
    """
    Validates flood tests with correct parallel execution assumptions.
    
    The Problem:
    - Old assertion: Time ≈ Sum(Task_Durations) [WRONG for parallel]
    - New assertion: Time ≈ ceil(Tasks/Workers) * Task_Time [CORRECT]
    """
    
    def calculate_expected_time(
        self,
        n_tasks: int,
        n_workers: int,
        task_time: float,
        spawn_tax: float = 0.0,
        mode: str = "ISOLATION"
    ) -> float:
        """
        Returns the theoretical lower bound for batch completion.
        
        Formula:
          Batches = ceil( Tasks / Workers )
          
          In ISOLATION Mode:
            Batch_Time = Task_Time + Spawn_Tax
            Total_Time = Batches * Batch_Time
          
          In POOLING Mode:
            Batch_Time = Task_Time
            Total_Time = Batches * Task_Time + Spawn_Tax (one-time warmup)
        
        Args:
            n_tasks: Number of tasks to process
            n_workers: Number of parallel workers
            task_time: Time per task (seconds)
            spawn_tax: Cost to spawn a worker (seconds)
            mode: "ISOLATION" or "POOLING"
        
        Returns:
            Expected completion time in seconds
        """
        batches = math.ceil(n_tasks / n_workers)
        
        if mode == "ISOLATION":
            # Spawn tax paid per batch (each task spawns its own worker)
            effective_task_time = task_time + spawn_tax
            return batches * effective_task_time
        
        elif mode == "POOLING":
            # Spawn tax paid once (pool warmup), then amortized to ~0
            # Workers are reused across batches
            warmup_time = spawn_tax * min(n_workers, n_tasks)  # Spawn pool once
            execution_time = batches * task_time
            return warmup_time + execution_time
        
        else:
            raise ValueError(f"Unknown mode: {mode}")
    
    def validate(
        self,
        actual: float,
        expected: float,
        tolerance: float = 0.25
    ) -> tuple[bool, str]:
        """
        Validate actual time against expected with tolerance.
        
        Args:
            actual: Measured completion time
            expected: Calculated expected time
            tolerance: Acceptable deviation (0.25 = 25%)
        
        Returns:
            (passed, message)
        """
        upper_limit = expected * (1 + tolerance)
        lower_limit = expected * (1 - tolerance)
        
        if lower_limit <= actual <= upper_limit:
            return True, f"✅ PASS: {actual:.2f}s (Expected ~{expected:.2f}s, ±{tolerance:.0%})"
        
        deviation = ((actual - expected) / expected) * 100
        return False, f"❌ FAIL: {actual:.2f}s (Expected ~{expected:.2f}s, deviation: {deviation:+.1f}%)"
    
    def analyze_flood_result(
        self,
        n_tasks: int,
        n_workers: int,
        task_time: float,
        actual_time: float,
        spawn_latencies: list[float] = None
    ) -> dict:
        """
        Comprehensive analysis of a flood test result.
        
        Returns diagnosis with recommended mode and expected performance.
        """
        spawn_tax = (
            sum(spawn_latencies) / len(spawn_latencies)
            if spawn_latencies else 0.2  # Default 200ms
        )
        
        # Calculate both modes
        expected_isolation = self.calculate_expected_time(
            n_tasks, n_workers, task_time, spawn_tax, "ISOLATION"
        )
        
        expected_pooling = self.calculate_expected_time(
            n_tasks, n_workers, task_time, spawn_tax, "POOLING"
        )
        
        # Determine which mode we're likely in
        deviation_isolation = abs(actual_time - expected_isolation) / expected_isolation
        deviation_pooling = abs(actual_time - expected_pooling) / expected_pooling
        
        likely_mode = "ISOLATION" if deviation_isolation < deviation_pooling else "POOLING"
        
        # Calculate theoretical speedup from pooling
        speedup = expected_isolation / expected_pooling
        
        return {
            'actual_time': actual_time,
            'expected_isolation': expected_isolation,
            'expected_pooling': expected_pooling,
            'likely_mode': likely_mode,
            'spawn_tax': spawn_tax,
            'potential_speedup': speedup,
            'recommendation': (
                "SWITCH TO POOLING" if likely_mode == "ISOLATION" and speedup > 1.5
                else "CURRENT MODE OPTIMAL"
            )
        }


if __name__ == "__main__":
    validator = FloodTestValidator()
    
    print("=" * 80)
    print("FLOOD TEST VALIDATOR - Correct Parallel Math")
    print("=" * 80)
    print()
    
    # Scenario 1: 100 tasks, 100 workers, 2s per task
    print("📊 Scenario 1: 100 tasks, 100 workers (max concurrency)")
    print("-" * 80)
    
    expected_iso = validator.calculate_expected_time(
        n_tasks=100,
        n_workers=100,
        task_time=2.0,
        spawn_tax=0.2,
        mode="ISOLATION"
    )
    
    expected_pool = validator.calculate_expected_time(
        n_tasks=100,
        n_workers=100,
        task_time=2.0,
        spawn_tax=0.2,
        mode="POOLING"
    )
    
    print(f"Expected (ISOLATION): {expected_iso:.2f}s  [each task pays 200ms spawn tax]")
    print(f"Expected (POOLING):   {expected_pool:.2f}s  [spawn tax paid once]")
    print(f"Speedup from pooling: {expected_iso/expected_pool:.2f}x")
    print()
    
    # Scenario 2: 100 tasks, 2 workers (limited concurrency)
    print("📊 Scenario 2: 100 tasks, 2 workers (constrained)")
    print("-" * 80)
    
    expected_iso_2 = validator.calculate_expected_time(
        n_tasks=100,
        n_workers=2,
        task_time=2.0,
        spawn_tax=0.2,
        mode="ISOLATION"
    )
    
    expected_pool_2 = validator.calculate_expected_time(
        n_tasks=100,
        n_workers=2,
        task_time=2.0,
        spawn_tax=0.2,
        mode="POOLING"
    )
    
    print(f"Expected (ISOLATION): {expected_iso_2:.2f}s  [50 batches × 2.2s]")
    print(f"Expected (POOLING):   {expected_pool_2:.2f}s  [50 batches × 2.0s + warmup]")
    print(f"Speedup from pooling: {expected_iso_2/expected_pool_2:.2f}x")
    print()
    
    # Validation test
    print("📊 Validation Test: Actual = 105s with 2 workers")
    print("-" * 80)
    
    passed, msg = validator.validate(
        actual=105.0,
        expected=expected_pool_2,
        tolerance=0.25
    )
    print(msg)
    print()
    
    # Full analysis
    print("📊 Full Analysis")
    print("-" * 80)
    analysis = validator.analyze_flood_result(
        n_tasks=100,
        n_workers=2,
        task_time=2.0,
        actual_time=105.0,
        spawn_latencies=[0.195, 0.200, 0.210, 0.205]
    )
    
    for key, value in analysis.items():
        if isinstance(value, float):
            print(f"{key:25s}: {value:.2f}")
        else:
            print(f"{key:25s}: {value}")
    
    print()
    print("✅ Validator ready for integration into chaos tests")
