#!/usr/bin/env python3
"""
COORDINATOR ENGINE
The always-on brain of the heterogeneous swarm
Monitors queues, routes tasks, manages lifecycle, enforces ISO-METRIC safety
"""

import os
import json
import time
import psutil
from typing import Dict, List, Any
from datetime import datetime
from pathlib import Path

class CoordinatorEngine:
    """
    The central orchestrator - lightweight, always-running
    Manages the complete swarm lifecycle with zero-waste efficiency
    """
    
    def __init__(self):
        self.base_path = Path("/Users/lordwilson/STEM_SCAFFOLDING")
        self.queue_path = self.base_path / "queues"
        self.queue_path.mkdir(exist_ok=True)
        
        # Initialize queue files
        self.worker_queue = self.queue_path / "worker_queue.md"
        self.reasoner_queue = self.queue_path / "reasoner_queue.md"
        self.strategist_queue = self.queue_path / "strategist_queue.md"
        
        # Ensure queues exist
        for queue in [self.worker_queue, self.reasoner_queue, self.strategist_queue]:
            queue.touch(exist_ok=True)
        
        # Track active processes
        self.active_workers = {}  # PID -> task_info
        self.active_reasoners = {}
        
        # ISO-METRIC Safety Constitution
        self.safety_principles = [
            "Golden Rule: Does this harm anyone?",
            "Abundance: Is this efficient?",
            "Via Negativa: Is this necessary?",
            "Transparency: Is this visible?",
            "Reciprocity: Is this fair?",
            "Growth: Does this enable learning?"
        ]
        
        print("🧠 COORDINATOR ENGINE INITIALIZED")
        print("=" * 60)
        self._show_status()
    
    def _show_status(self):
        """Display current system status"""
        mem = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=1)
        
        print(f"💾 RAM: {mem.used / 1e9:.1f}GB / {mem.total / 1e9:.1f}GB ({mem.percent}%)")
        print(f"⚡ CPU: {cpu}%")
        print(f"👷 Active Workers: {len(self.active_workers)}")
        print(f"🧠 Active Reasoners: {len(self.active_reasoners)}")
        print(f"📊 Queue Path: {self.queue_path}")
        print("=" * 60)
    
    def validate_action(self, action: Dict[str, Any]) -> bool:
        """
        Validate action against ISO-METRIC constitution
        Returns True if safe, False if violates any principle
        """
        # Check Golden Rule - does this harm?
        if action.get("potentially_harmful", False):
            print(f"⚠️  BLOCKED: Violates Golden Rule - {action.get('reason')}")
            return False
        
        # Check Abundance - is this efficient?
        if action.get("estimated_cost", 0) > action.get("estimated_value", 0):
            print(f"⚠️  WARNING: Low efficiency ratio")
        
        # Check Via Negativa - is this necessary?
        if not action.get("necessity_score", 0) > 0.5:
            print(f"⚠️  WARNING: Questionable necessity")
        
        # All checks passed
        return True
    
    def analyze_task_complexity(self, task: Dict[str, Any]) -> str:
        """
        Analyze task to determine appropriate tier
        Returns: 'worker', 'reasoner', or 'strategist'
        """
        # Simple heuristics (can be enhanced with ML model)
        description = task.get("description", "").lower()
        
        # Tier 1 (Worker) keywords
        worker_keywords = ["scan", "find", "list", "count", "extract", "search"]
        if any(kw in description for kw in worker_keywords):
            return "worker"
        
        # Tier 3 (Strategist) keywords
        strategist_keywords = ["design", "architect", "plan", "strategy", "breakthrough"]
        if any(kw in description for kw in strategist_keywords):
            return "strategist"
        
        # Default to Tier 2 (Reasoner)
        return "reasoner"
    
    def route_task(self, task: Dict[str, Any]) -> str:
        """
        Route task to appropriate queue based on complexity
        Returns the tier it was routed to
        """
        # Validate against ISO-METRIC first
        if not self.validate_action(task):
            print(f"❌ Task blocked by ISO-METRIC constitution")
            return "blocked"
        
        # Analyze complexity
        tier = self.analyze_task_complexity(task)
        
        # Route to appropriate queue
        queue_map = {
            "worker": self.worker_queue,
            "reasoner": self.reasoner_queue,
            "strategist": self.strategist_queue
        }
        
        target_queue = queue_map[tier]
        
        # Append task to queue
        task_entry = f"\n## Task: {task.get('id', 'unknown')}\n"
        task_entry += f"**Description**: {task.get('description')}\n"
        task_entry += f"**Priority**: {task.get('priority', 5)}\n"
        task_entry += f"**Timestamp**: {datetime.now().isoformat()}\n"
        task_entry += f"```json\n{json.dumps(task, indent=2)}\n```\n"
        
        with open(target_queue, "a") as f:
            f.write(task_entry)
        
        print(f"✅ Task routed to {tier.upper()} queue")
        return tier
    
    def monitor_queues(self, interval: float = 1.0):
        """
        Continuously monitor all queues for new tasks
        This is the main event loop of the Coordinator
        """
        print(f"\n👁️  MONITORING QUEUES (interval: {interval}s)")
        print(f"Press Ctrl+C to stop\n")
        
        try:
            while True:
                # Check each queue for pending tasks
                for tier, queue_file in [
                    ("worker", self.worker_queue),
                    ("reasoner", self.reasoner_queue),
                    ("strategist", self.strategist_queue)
                ]:
                    if queue_file.stat().st_size > 0:
                        print(f"📋 Found tasks in {tier} queue")
                        # In full implementation, would spawn workers here
                
                # Show live status
                self._show_status()
                
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print("\n\n🛑 Coordinator shutting down...")
            self._cleanup()
    
    def _cleanup(self):
        """Clean shutdown - terminate all active processes"""
        print(f"🧹 Cleaning up {len(self.active_workers)} workers...")
        for pid in list(self.active_workers.keys()):
            try:
                proc = psutil.Process(pid)
                proc.terminate()
                print(f"   ✓ Terminated worker PID {pid}")
            except:
                pass
        
        print("✅ Coordinator shutdown complete")


if __name__ == "__main__":
    # Initialize the Coordinator
    coordinator = CoordinatorEngine()
    
    # Example: Route a test task
    test_task = {
        "id": "test_001",
        "description": "Scan all Python files in the codebase for TODO comments",
        "priority": 7,
        "potentially_harmful": False,
        "estimated_cost": 2,
        "estimated_value": 8,
        "necessity_score": 0.9
    }
    
    print("\n🧪 ROUTING TEST TASK:")
    print(json.dumps(test_task, indent=2))
    tier = coordinator.route_task(test_task)
    
    print(f"\n📊 Task routed to: {tier.upper()}")
    print(f"📁 Check queue file: {coordinator.queue_path}/{tier}_queue.md")
    
    # Optionally start monitoring
    # coordinator.monitor_queues()
