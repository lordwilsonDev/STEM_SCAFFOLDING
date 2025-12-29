#!/usr/bin/env python3
"""
DYNAMIC WORKER SPAWNER
Spawns and manages parallel worker instances with zero-waste efficiency
Tracks PIDs, monitors completion, instantly frees resources
"""

import subprocess
import psutil
import time
import json
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class WorkerInstance:
    """Represents a single spawned worker"""
    pid: int
    tier: str  # "worker", "reasoner", or "strategist"
    model: str  # e.g., "bitnet-2b", "qwen2.5:7b"
    task_id: str
    task_description: str
    spawned_at: datetime
    status: str  # "running", "completed", "failed"

class DynamicWorkerSpawner:
    """
    The execution arm of the Coordinator
    Manages the complete lifecycle of worker instances
    """
    
    def __init__(self):
        # Tier configurations (from HSIP protocol)
        self.tier_configs = {
            "worker": {
                "model": "bitnet-2b",
                "ram_per_instance": 0.4,  # GB
                "max_concurrent": 100
            },
            "reasoner": {
                "model": "qwen2.5:7b",
                "ram_per_instance": 3.5,  # GB
                "max_concurrent": 10
            },
            "strategist": {
                "model": "deepseek-coder-v3",  # API-based, no local spawn
                "ram_per_instance": 0,
                "max_concurrent": 1
            }
        }
        
        # Track all active instances
        self.active_instances: Dict[int, WorkerInstance] = {}
        
        print("🚀 DYNAMIC WORKER SPAWNER INITIALIZED")
        print("=" * 60)
        self._show_capacity()
    
    def _show_capacity(self):
        """Display current swarm capacity"""
        mem = psutil.virtual_memory()
        available_gb = mem.available / 1e9
        
        print(f"💾 Available RAM: {available_gb:.1f}GB")
        print(f"👷 Active Workers: {len([i for i in self.active_instances.values() if i.tier == 'worker'])}")
        print(f"🧠 Active Reasoners: {len([i for i in self.active_instances.values() if i.tier == 'reasoner'])}")
        
        # Calculate max capacity
        worker_capacity = int(available_gb / self.tier_configs["worker"]["ram_per_instance"])
        reasoner_capacity = int(available_gb / self.tier_configs["reasoner"]["ram_per_instance"])
        
        print(f"📊 Max Worker Capacity: {min(worker_capacity, 100)} instances")
        print(f"📊 Max Reasoner Capacity: {min(reasoner_capacity, 10)} instances")
        print("=" * 60)
    
    def spawn_worker(self, task: Dict, tier: str = "worker") -> Optional[int]:
        """
        Spawn a single worker instance
        Returns PID if successful, None if failed
        """
        config = self.tier_configs[tier]
        model = config["model"]
        
        # Check capacity
        current_count = len([i for i in self.active_instances.values() if i.tier == tier])
        if current_count >= config["max_concurrent"]:
            print(f"⚠️  Cannot spawn: {tier} limit reached ({config['max_concurrent']})")
            return None
        
        # Check available RAM
        mem = psutil.virtual_memory()
        available_gb = mem.available / 1e9
        required_gb = config["ram_per_instance"]
        
        if available_gb < required_gb:
            print(f"⚠️  Cannot spawn: Insufficient RAM ({available_gb:.1f}GB < {required_gb}GB)")
            return None
        
        # Spawn the process
        try:
            # Use ollama to run the model
            cmd = ["ollama", "run", model, "--format", "json"]
            
            # Create the process
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Create worker instance record
            instance = WorkerInstance(
                pid=process.pid,
                tier=tier,
                model=model,
                task_id=task.get("id", "unknown"),
                task_description=task.get("description", ""),
                spawned_at=datetime.now(),
                status="running"
            )
            
            # Track it
            self.active_instances[process.pid] = instance
            
            print(f"✅ Spawned {tier} instance:")
            print(f"   PID: {process.pid}")
            print(f"   Model: {model}")
            print(f"   Task: {task.get('description', 'No description')[:50]}...")
            
            return process.pid
            
        except Exception as e:
            print(f"❌ Failed to spawn {tier}: {e}")
            return None
    
    def spawn_swarm(self, tasks: List[Dict], tier: str = "worker", max_parallel: int = 100):
        """
        Spawn multiple workers in parallel for a swarm task
        This is the CORE of the heterogeneous swarm intelligence
        """
        print(f"\n🌊 SPAWNING {tier.upper()} SWARM")
        print(f"   Tasks: {len(tasks)}")
        print(f"   Max Parallel: {max_parallel}")
        print("=" * 60)
        
        spawned_pids = []
        
        for i, task in enumerate(tasks[:max_parallel]):
            pid = self.spawn_worker(task, tier)
            if pid:
                spawned_pids.append(pid)
                print(f"   [{i+1}/{len(tasks)}] Spawned PID {pid}")
            
            # Small delay to prevent overwhelming the system
            time.sleep(0.1)
        
        print(f"\n✅ Swarm spawned: {len(spawned_pids)} active instances")
        return spawned_pids
    
    def terminate_worker(self, pid: int) -> bool:
        """
        Terminate a worker instance and free resources immediately
        Returns True if successful
        """
        if pid not in self.active_instances:
            print(f"⚠️  PID {pid} not found in active instances")
            return False
        
        try:
            process = psutil.Process(pid)
            process.terminate()
            process.wait(timeout=3)
            
            # Update status
            instance = self.active_instances[pid]
            instance.status = "completed"
            
            # Calculate runtime
            runtime = (datetime.now() - instance.spawned_at).total_seconds()
            
            print(f"✅ Terminated {instance.tier} PID {pid}")
            print(f"   Runtime: {runtime:.1f}s")
            print(f"   Task: {instance.task_description[:50]}...")
            
            # Remove from active tracking
            del self.active_instances[pid]
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to terminate PID {pid}: {e}")
            return False
    
    def monitor_and_reap(self, check_interval: float = 1.0):
        """
        Continuously monitor workers and terminate completed ones
        This is the "zero waste" reaper that frees resources instantly
        """
        print(f"\n👁️  MONITORING {len(self.active_instances)} ACTIVE WORKERS")
        print("=" * 60)
        
        try:
            while len(self.active_instances) > 0:
                for pid in list(self.active_instances.keys()):
                    try:
                        process = psutil.Process(pid)
                        
                        # Check if process is still running
                        if not process.is_running():
                            print(f"🔄 Worker {pid} completed, reaping...")
                            self.terminate_worker(pid)
                    
                    except psutil.NoSuchProcess:
                        # Process already terminated
                        if pid in self.active_instances:
                            del self.active_instances[pid]
                
                time.sleep(check_interval)
            
            print("\n✅ All workers completed")
            
        except KeyboardInterrupt:
            print("\n\n🛑 Monitoring interrupted, cleaning up...")
            self.terminate_all()
    
    def terminate_all(self):
        """Emergency shutdown - terminate ALL active workers"""
        print(f"\n🧹 Terminating all {len(self.active_instances)} workers...")
        
        for pid in list(self.active_instances.keys()):
            self.terminate_worker(pid)
        
        print("✅ All workers terminated")


if __name__ == "__main__":
    # Test the spawner
    spawner = DynamicWorkerSpawner()
    
    # Create test tasks for a scanner swarm
    test_tasks = [
        {
            "id": f"scan_{i:03d}",
            "description": f"Scan file batch {i} for patterns",
            "type": "file_scan"
        }
        for i in range(5)  # Test with 5 workers
    ]
    
    print("\n🧪 TEST: Spawning mini swarm (5 workers)")
    print("=" * 60)
    
    # Spawn the swarm
    pids = spawner.spawn_swarm(test_tasks, tier="worker", max_parallel=5)
    
    print(f"\n📊 Swarm Status:")
    print(f"   Active: {len(spawner.active_instances)}")
    print(f"   PIDs: {pids}")
    
    # Monitor (would normally wait for tasks to complete)
    print("\n⏸️  Press Ctrl+C to terminate swarm\n")
    # spawner.monitor_and_reap()  # Uncomment to start monitoring
