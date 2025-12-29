#!/usr/bin/env python3
"""
==============================================================================
CONCURRENCY GUARD - M1 Production Limits
==============================================================================
Lord Protocol v2.0 - SRE Final Mile

Enforces hard limits on the 16GB M1 Mac Mini to prevent:
1. Swap-Lock Death Spiral (RAM exhaustion)
2. Worker Overcrowding (too many concurrent processes)
3. Memory Starvation (MLX + Workers fighting for RAM)

The M1 16GB unified memory architecture requires careful balancing:
- macOS Base: ~3-4GB
- MLX Model: ~5-6GB
- Xcode (if open): ~2-3GB
- Workers: Remaining (~4GB for 4 workers @ 1GB each)

==============================================================================
"""

import os
import sys
import resource
import multiprocessing
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

# =============================================================================
# CONFIGURATION
# =============================================================================

@dataclass
class ProductionLimits:
    """Hard limits for 16GB M1 Mac Mini production environment"""
    
    # Memory Limits (in MB)
    TOTAL_RAM_MB: int = 16384          # 16GB total
    MACOS_RESERVE_MB: int = 4096       # 4GB for macOS
    MLX_RESERVE_MB: int = 6144         # 6GB for primary model
    XCODE_BUFFER_MB: int = 2048        # 2GB if Xcode is open
    WORKER_BUDGET_MB: int = 4096       # 4GB for all workers
    
    # Worker Limits
    MAX_WORKERS: int = 4               # Sweet spot for M1 16GB
    WORKER_RAM_MB: int = 1024          # 1GB per worker max
    
    # Process Limits
    MAX_OPEN_FILES: int = 4096         # File descriptor limit
    MAX_PROCESSES: int = 512           # Fork limit
    
    def get_available_worker_ram(self, xcode_open: bool = False) -> int:
        """Calculate available RAM for workers based on current state"""
        reserved = self.MACOS_RESERVE_MB + self.MLX_RESERVE_MB
        if xcode_open:
            reserved += self.XCODE_BUFFER_MB
        return max(0, self.TOTAL_RAM_MB - reserved)

LIMITS = ProductionLimits()

# =============================================================================
# RESOURCE ENFORCEMENT
# =============================================================================

def set_memory_limit(limit_mb: int) -> bool:
    """
    Set soft memory limit for the current process.
    
    On macOS, RLIMIT_AS (address space) is the closest to a RAM limit.
    Note: This is a soft limit and can be exceeded temporarily.
    """
    try:
        limit_bytes = limit_mb * 1024 * 1024
        
        # Get current limits
        soft, hard = resource.getrlimit(resource.RLIMIT_AS)
        
        # Set new soft limit (can't exceed hard limit set by system)
        new_soft = min(limit_bytes, hard) if hard != resource.RLIM_INFINITY else limit_bytes
        
        resource.setrlimit(resource.RLIMIT_AS, (new_soft, hard))
        
        return True
    except (ValueError, OSError) as e:
        print(f"⚠️  Memory limit failed (requires higher permissions): {e}")
        return False

def set_file_limit(limit: int) -> bool:
    """Set maximum open file descriptors."""
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        new_soft = min(limit, hard)
        resource.setrlimit(resource.RLIMIT_NOFILE, (new_soft, hard))
        return True
    except (ValueError, OSError):
        return False

def get_optimal_worker_count(task_ram_mb: int = 400) -> int:
    """
    Calculate optimal worker count based on task memory requirements.
    
    Args:
        task_ram_mb: Expected RAM per task in MB (default: 400MB for code analysis)
    
    Returns:
        Optimal worker count (never exceeds MAX_WORKERS)
    """
    available_ram = LIMITS.get_available_worker_ram(xcode_open=_is_xcode_running())
    
    # Calculate based on memory
    memory_based = max(1, available_ram // task_ram_mb)
    
    # Also consider CPU cores (use efficiency cores for workers)
    total_cores = multiprocessing.cpu_count()
    # M1 has 4 E-cores, leave 2 for system
    cpu_based = max(1, (total_cores // 2) - 2)
    
    # Take the minimum of memory-based and CPU-based limits
    optimal = min(memory_based, cpu_based, LIMITS.MAX_WORKERS)
    
    return optimal

def _is_xcode_running() -> bool:
    """Check if Xcode is currently running."""
    import subprocess
    try:
        result = subprocess.run(
            ["pgrep", "-x", "Xcode"],
            capture_output=True
        )
        return result.returncode == 0
    except Exception:
        return False

# =============================================================================
# PRODUCTION GUARD
# =============================================================================

class ConcurrencyGuard:
    """
    Production-grade concurrency guard for M1 Mac Mini.
    
    Ensures the system never enters the Swap-Lock death spiral by:
    1. Capping worker count based on available memory
    2. Setting process memory limits
    3. Monitoring for Xcode/MLX conflicts
    """
    
    def __init__(self):
        self.worker_count = get_optimal_worker_count()
        self.limits_applied = False
        
    def apply_production_limits(self) -> int:
        """
        Apply production limits and return safe worker count.
        
        Returns:
            Number of workers safe to spawn
        """
        if self.limits_applied:
            return self.worker_count
        
        print(f"🏰 Concurrency Guard: Activating...")
        
        # Set per-worker memory limit
        worker_limit = LIMITS.WORKER_RAM_MB
        if set_memory_limit(worker_limit):
            print(f"   ✓ Memory limit: {worker_limit}MB per worker")
        
        # Set file descriptor limit
        if set_file_limit(LIMITS.MAX_OPEN_FILES):
            print(f"   ✓ File descriptors: {LIMITS.MAX_OPEN_FILES}")
        
        # Calculate optimal workers
        xcode_running = _is_xcode_running()
        available_ram = LIMITS.get_available_worker_ram(xcode_running)
        
        print(f"   ✓ Available RAM: {available_ram}MB")
        print(f"   ✓ Xcode detected: {'Yes' if xcode_running else 'No'}")
        print(f"   ✓ Worker count: {self.worker_count}")
        
        self.limits_applied = True
        
        print(f"")
        print(f"🏰 Shield Active: Swarm capped at {self.worker_count} workers | RAM Limit: {worker_limit}MB/worker")
        
        return self.worker_count
    
    def get_worker_count(self) -> int:
        """Get the safe worker count (applies limits if not already applied)."""
        if not self.limits_applied:
            self.apply_production_limits()
        return self.worker_count
    
    def recalculate(self) -> int:
        """Recalculate limits (e.g., if Xcode was opened/closed)."""
        self.worker_count = get_optimal_worker_count()
        return self.worker_count

# =============================================================================
# GLOBAL GUARD INSTANCE
# =============================================================================

# Singleton for easy import
_guard: Optional[ConcurrencyGuard] = None

def get_guard() -> ConcurrencyGuard:
    """Get the global ConcurrencyGuard instance."""
    global _guard
    if _guard is None:
        _guard = ConcurrencyGuard()
    return _guard

def apply_production_limits() -> int:
    """Apply production limits and return safe worker count."""
    return get_guard().apply_production_limits()

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="M1 Concurrency Guard")
    parser.add_argument("--apply", action="store_true", help="Apply production limits")
    parser.add_argument("--status", action="store_true", help="Show current limits")
    args = parser.parse_args()
    
    guard = ConcurrencyGuard()
    
    if args.apply:
        workers = guard.apply_production_limits()
        print(f"\n✅ Production limits applied. Safe worker count: {workers}")
        
    elif args.status:
        print("\n📊 Concurrency Guard Status:")
        print(f"   Total RAM: {LIMITS.TOTAL_RAM_MB}MB")
        print(f"   macOS Reserve: {LIMITS.MACOS_RESERVE_MB}MB")
        print(f"   MLX Reserve: {LIMITS.MLX_RESERVE_MB}MB")
        print(f"   Worker Budget: {LIMITS.WORKER_BUDGET_MB}MB")
        print(f"   Max Workers: {LIMITS.MAX_WORKERS}")
        print(f"   Xcode Running: {_is_xcode_running()}")
        print(f"   Optimal Workers: {get_optimal_worker_count()}")
        
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
