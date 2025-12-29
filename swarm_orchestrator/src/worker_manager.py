#!/usr/bin/env python3
"""
Worker Manager
Manages AI instance lifecycle (spawn/terminate)

Implements Zero Waste Architecture:
- Spawn only when tasks exist
- Terminate immediately on completion
- No idle workers consuming resources
"""

import asyncio
import subprocess
import psutil
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime
import logging
import signal

from task_queue import TaskTier

logger = logging.getLogger(__name__)


@dataclass
class WorkerInstance:
    """Represents a running AI worker"""
    id: str
    tier: TaskTier
    pid: int
    task_id: Optional[str]
    started_at: datetime
    memory_mb: float = 0.0
    status: str = "running"  # running, idle, zombie
    heartbeat_at: datetime = None
    
    def __post_init__(self):
        self.heartbeat_at = self.started_at


class WorkerManager:
    """
    Manages the lifecycle of AI worker instances.
    
    Key features:
    - Spawn workers on-demand
    - Monitor resource usage
    - Detect zombie processes
    - Terminate on task completion
    """
    
    def __init__(self, max_workers_per_tier: Dict[TaskTier, int] = None):
        self.active_workers: Dict[str, WorkerInstance] = {}
        self.max_workers_per_tier = max_workers_per_tier or {
            TaskTier.WORKER: 100,      # Can spawn up to 100 workers
            TaskTier.REASONER: 10,     # Max 10 reasoners
            TaskTier.STRATEGIST: 1,    # Only 1 strategist at a time
        }
        self._worker_counter = 0
        
    async def spawn_worker(self, tier: TaskTier, task_id: str) -> Optional[WorkerInstance]:
        """
        Spawn a new worker instance for a specific tier and task.
        
        Returns:
            WorkerInstance if successful, None if at capacity
        """
        # Check if we're at capacity for this tier
        tier_count = len([w for w in self.active_workers.values() if w.tier == tier])
        if tier_count >= self.max_workers_per_tier[tier]:
            logger.warning(f"⚠️ At capacity for {tier.value}: {tier_count}/{self.max_workers_per_tier[tier]}")
            return None
            
        # Generate worker ID
        self._worker_counter += 1
        worker_id = f"{tier.value}_{self._worker_counter:04d}"
        
        # Spawn the process
        try:
            # For now, simulate with a simple Python process
            # In production, this would spawn actual MLX/Ollama inference
            if tier == TaskTier.WORKER:
                # Lightweight worker (BitNet)
                cmd = ["python3", "-c", f"import time; print('Worker {worker_id} processing task {task_id}'); time.sleep(2)"]
                memory_estimate = 400  # 0.4GB
            elif tier == TaskTier.REASONER:
                # Medium reasoner (Llama 3.2 3B)
                cmd = ["python3", "-c", f"import time; print('Reasoner {worker_id} analyzing task {task_id}'); time.sleep(5)"]
                memory_estimate = 3000  # 3GB
            else:  # STRATEGIST
                # API-based, minimal local memory
                cmd = ["python3", "-c", f"import time; print('Strategist {worker_id} strategizing task {task_id}'); time.sleep(10)"]
                memory_estimate = 100  # API calls, minimal memory
                
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=lambda: signal.signal(signal.SIGTERM, signal.SIG_DFL)
            )
            
            worker = WorkerInstance(
                id=worker_id,
                tier=tier,
                pid=process.pid,
                task_id=task_id,
                started_at=datetime.now(),
                memory_mb=memory_estimate
            )
            
            self.active_workers[worker_id] = worker
            
            logger.info(f"🚀 Spawned {tier.value} worker: {worker_id} (PID={process.pid}, RAM~{memory_estimate}MB)")
            
            return worker
            
        except Exception as e:
            logger.error(f"❌ Failed to spawn worker: {e}")
            return None
            
    async def terminate_worker(self, worker_id: str) -> bool:
        """
        Terminate a worker instance.
        
        Part of Zero Waste Architecture.
        """
        if worker_id not in self.active_workers:
            logger.warning(f"⚠️ Worker {worker_id} not found")
            return False
            
        worker = self.active_workers[worker_id]
        
        try:
            # Try graceful termination first
            try:
                process = psutil.Process(worker.pid)
                process.terminate()
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                # Force kill if necessary
                process.kill()
                process.wait(timeout=1)
                
            del self.active_workers[worker_id]
            
            duration = (datetime.now() - worker.started_at).total_seconds()
            logger.info(f"🛑 Terminated worker: {worker_id} (PID={worker.pid}, ran for {duration:.1f}s)")
            
            return True
            
        except psutil.NoSuchProcess:
            # Process already dead
            del self.active_workers[worker_id]
            logger.warning(f"⚠️ Worker {worker_id} already terminated")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to terminate worker {worker_id}: {e}")
            return False
            
    async def update_heartbeat(self, worker_id: str):
        """Update worker's heartbeat timestamp"""
        if worker_id in self.active_workers:
            self.active_workers[worker_id].heartbeat_at = datetime.now()
            
    async def check_worker_health(self, worker_id: str) -> bool:
        """
        Check if a worker is healthy.
        
        Used by SHIS to detect zombies.
        """
        if worker_id not in self.active_workers:
            return False
            
        worker = self.active_workers[worker_id]
        
        try:
            process = psutil.Process(worker.pid)
            
            # Check if process is still running
            if not process.is_running():
                worker.status = "zombie"
                return False
                
            # Check heartbeat (should update every 30s)
            heartbeat_age = (datetime.now() - worker.heartbeat_at).total_seconds()
            if heartbeat_age > 60:  # 1 minute without heartbeat
                logger.warning(f"⚠️ Worker {worker_id} heartbeat stale: {heartbeat_age:.0f}s")
                worker.status = "zombie"
                return False
                
            # Check memory usage
            memory_info = process.memory_info()
            worker.memory_mb = memory_info.rss / 1024 / 1024
            
            return True
            
        except psutil.NoSuchProcess:
            worker.status = "zombie"
            return False
            
    async def get_tier_stats(self, tier: TaskTier) -> Dict:
        """Get statistics for a specific tier"""
        tier_workers = [w for w in self.active_workers.values() if w.tier == tier]
        
        total_memory = sum(w.memory_mb for w in tier_workers)
        
        return {
            'count': len(tier_workers),
            'max': self.max_workers_per_tier[tier],
            'memory_mb': total_memory,
            'utilization': len(tier_workers) / self.max_workers_per_tier[tier]
        }
        
    async def get_all_stats(self) -> Dict:
        """Get complete worker statistics"""
        stats = {
            'total_workers': len(self.active_workers),
            'total_memory_mb': sum(w.memory_mb for w in self.active_workers.values()),
            'by_tier': {}
        }
        
        for tier in TaskTier:
            stats['by_tier'][tier.value] = await self.get_tier_stats(tier)
            
        return stats


# Quick test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    async def test_worker_manager():
        manager = WorkerManager()
        
        # Spawn a worker
        worker = await manager.spawn_worker(TaskTier.WORKER, "test_task_001")
        if worker:
            print(f"Spawned worker: {worker.id}")
            
            # Wait a bit
            await asyncio.sleep(3)
            
            # Check health
            healthy = await manager.check_worker_health(worker.id)
            print(f"Worker healthy: {healthy}")
            
            # Get stats
            stats = await manager.get_all_stats()
            print(f"Stats: {stats}")
            
            # Terminate
            await manager.terminate_worker(worker.id)
            
    asyncio.run(test_worker_manager())
