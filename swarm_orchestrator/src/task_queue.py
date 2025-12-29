#!/usr/bin/env python3
"""
Task Queue System
Priority-based task management with complexity analysis and tier routing
"""

import asyncio
from enum import Enum
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
import uuid
import logging

logger = logging.getLogger(__name__)


class TaskTier(Enum):
    """Three-tier heterogeneous architecture"""
    WORKER = "worker"          # Tier 1: Simple, fast, parallel (BitNet 0.4GB)
    REASONER = "reasoner"      # Tier 2: Complex analysis (Llama 3.2 3B, 2-4GB)
    STRATEGIST = "strategist"  # Tier 3: Breakthrough decisions (API models)


class TaskStatus(Enum):
    """Task lifecycle states"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRY = "retry"


@dataclass
class Task:
    """A unit of work for the swarm"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: str = ""  # e.g., 'code_scan', 'analysis', 'refactor'
    params: Dict[str, Any] = field(default_factory=dict)
    tier: TaskTier = TaskTier.WORKER
    priority: int = 5  # 1-10, higher = more urgent
    status: TaskStatus = TaskStatus.PENDING
    retries: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    worker_id: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    
    def complexity_score(self) -> float:
        """
        Calculate task complexity (0.0-1.0) for tier routing.
        
        Simple tasks → Worker (0.0-0.3)
        Complex tasks → Reasoner (0.3-0.7)
        Breakthrough → Strategist (0.7-1.0)
        """
        score = 0.0
        
        # Base complexity by type
        complexity_map = {
            'code_scan': 0.1,
            'file_read': 0.1,
            'pattern_match': 0.2,
            'code_analysis': 0.5,
            'root_cause': 0.6,
            'architecture_design': 0.8,
            'novel_solution': 0.9,
        }
        score += complexity_map.get(self.type, 0.5)
        
        # Adjust for data size
        if 'file_count' in self.params:
            file_count = self.params['file_count']
            if file_count > 1000:
                score += 0.1  # Large codebase
                
        # Adjust for dependencies
        if 'requires_context' in self.params and self.params['requires_context']:
            score += 0.2
            
        return min(score, 1.0)
        
    def determine_tier(self) -> TaskTier:
        """Automatically determine which tier should handle this task"""
        complexity = self.complexity_score()
        
        if complexity < 0.3:
            return TaskTier.WORKER
        elif complexity < 0.7:
            return TaskTier.REASONER
        else:
            return TaskTier.STRATEGIST


class TaskQueue:
    """
    Priority-based task queue with automatic tier routing.
    
    Implements Hierarchical Efficiency:
    - Simple tasks → Workers
    - Complex tasks → Reasoners
    - Breakthrough tasks → Strategists
    """
    
    def __init__(self):
        self.pending_tasks: List[Task] = []
        self.running_tasks: Dict[str, Task] = {}
        self.completed_tasks: List[Task] = []
        self.failed_tasks: List[Task] = []
        self._lock = asyncio.Lock()
        
    async def submit(self, task: Task) -> str:
        """
        Submit a task to the queue.
        
        Returns:
            task_id: str
        """
        async with self._lock:
            # Auto-determine tier if not set
            if task.tier == TaskTier.WORKER and task.type != 'code_scan':
                task.tier = task.determine_tier()
                
            self.pending_tasks.append(task)
            
            # Sort by priority (higher first)
            self.pending_tasks.sort(key=lambda t: t.priority, reverse=True)
            
            logger.info(f"📥 Task submitted: {task.id[:8]} (type={task.type}, tier={task.tier.value}, priority={task.priority})")
            
            return task.id
            
    async def get_next_task(self, tier: TaskTier) -> Optional[Task]:
        """
        Get the next pending task for a specific tier.
        
        Implements tier-based routing.
        """
        async with self._lock:
            # Find highest priority task for this tier
            for task in self.pending_tasks:
                if task.tier == tier:
                    self.pending_tasks.remove(task)
                    task.status = TaskStatus.RUNNING
                    task.started_at = datetime.now()
                    self.running_tasks[task.id] = task
                    
                    logger.info(f"🎯 Task assigned: {task.id[:8]} → {tier.value}")
                    
                    return task
                    
            return None
            
    async def complete_task(self, task_id: str, result: Any = None):
        """Mark a task as completed successfully"""
        async with self._lock:
            if task_id in self.running_tasks:
                task = self.running_tasks.pop(task_id)
                task.status = TaskStatus.COMPLETED
                task.completed_at = datetime.now()
                task.result = result
                self.completed_tasks.append(task)
                
                duration = (task.completed_at - task.started_at).total_seconds()
                logger.info(f"✅ Task completed: {task_id[:8]} in {duration:.2f}s")
                
    async def fail_task(self, task_id: str, error: str):
        """Mark a task as failed and handle retry logic"""
        async with self._lock:
            if task_id in self.running_tasks:
                task = self.running_tasks.pop(task_id)
                task.error = error
                task.retries += 1
                
                if task.retries < task.max_retries:
                    # Retry the task
                    task.status = TaskStatus.RETRY
                    self.pending_tasks.append(task)
                    logger.warning(f"⚠️ Task failed: {task_id[:8]}, retry {task.retries}/{task.max_retries}")
                    
                    # If failed 3 times on Worker, escalate to Reasoner for analysis
                    if task.retries >= 3 and task.tier == TaskTier.WORKER:
                        logger.info(f"🔼 Escalating to Reasoner for root cause analysis")
                        # Create analysis task
                        analysis_task = Task(
                            type='root_cause',
                            params={'failed_task': task.id, 'error': error},
                            tier=TaskTier.REASONER,
                            priority=8  # High priority
                        )
                        await self.submit(analysis_task)
                else:
                    # Max retries exceeded
                    task.status = TaskStatus.FAILED
                    self.failed_tasks.append(task)
                    logger.error(f"❌ Task permanently failed: {task_id[:8]} after {task.retries} retries")
                    
    async def get_stats(self) -> Dict[str, Any]:
        """Get queue statistics for monitoring"""
        async with self._lock:
            return {
                'pending': len(self.pending_tasks),
                'running': len(self.running_tasks),
                'completed': len(self.completed_tasks),
                'failed': len(self.failed_tasks),
                'by_tier': {
                    'worker': len([t for t in self.pending_tasks if t.tier == TaskTier.WORKER]),
                    'reasoner': len([t for t in self.pending_tasks if t.tier == TaskTier.REASONER]),
                    'strategist': len([t for t in self.pending_tasks if t.tier == TaskTier.STRATEGIST]),
                }
            }


# Quick test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    async def test_queue():
        queue = TaskQueue()
        
        # Submit tasks with different complexities
        task1 = Task(type='code_scan', params={'file_count': 100}, priority=5)
        task2 = Task(type='code_analysis', params={'requires_context': True}, priority=7)
        task3 = Task(type='architecture_design', params={}, priority=9)
        
        await queue.submit(task1)
        await queue.submit(task2)
        await queue.submit(task3)
        
        # Check tiers
        print(f"Task 1 tier: {task1.determine_tier()}")  # Should be WORKER
        print(f"Task 2 tier: {task2.determine_tier()}")  # Should be REASONER
        print(f"Task 3 tier: {task3.determine_tier()}")  # Should be STRATEGIST
        
        # Get stats
        stats = await queue.get_stats()
        print(f"Queue stats: {stats}")
        
    asyncio.run(test_queue())
