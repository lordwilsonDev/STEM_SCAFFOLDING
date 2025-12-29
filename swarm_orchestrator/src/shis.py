#!/usr/bin/env python3
"""
SHIS - Swarm Immune System
Autonomous self-healing for near-perfect uptime

Core functions:
1. Heartbeat monitoring
2. Zombie process detection
3. Auto-healing (terminate + respawn)
4. Error escalation to Reasoners
"""

import asyncio
from typing import Dict
from datetime import datetime, timedelta
import logging

from worker_manager import WorkerManager
from task_queue import TaskQueue, TaskTier, Task

logger = logging.getLogger(__name__)


class SHIS:
    """
    Swarm Immune System (SHIS)
    
    Implements Error-Inversion (VIAGROWTH):
    - Errors are learning opportunities
    - Failed tasks escalate to Reasoners for root cause analysis
    - System learns from failures and adapts
    """
    
    def __init__(self, worker_manager: WorkerManager, task_queue: TaskQueue):
        self.worker_manager = worker_manager
        self.task_queue = task_queue
        self.healing_log = []
        self.is_running = False
        
    async def start(self):
        """Start the immune system monitoring loop"""
        self.is_running = True
        logger.info("🛡️ SHIS (Swarm Immune System) activated")
        
        # Run monitoring loop
        asyncio.create_task(self._monitoring_loop())
        
    async def stop(self):
        """Stop the immune system"""
        self.is_running = False
        logger.info("🛡️ SHIS deactivated")
        
    async def _monitoring_loop(self):
        """
        Continuous monitoring loop.
        
        Checks all workers every 5 seconds for health issues.
        """
        while self.is_running:
            try:
                await self._scan_for_zombies()
                await asyncio.sleep(5)  # Check every 5 seconds
            except Exception as e:
                logger.error(f"❌ SHIS monitoring error: {e}")
                await asyncio.sleep(10)  # Back off on errors
                
    async def _scan_for_zombies(self):
        """Scan all active workers for zombie processes"""
        worker_ids = list(self.worker_manager.active_workers.keys())
        
        for worker_id in worker_ids:
            worker = self.worker_manager.active_workers.get(worker_id)
            if not worker:
                continue
                
            # Check health
            healthy = await self.worker_manager.check_worker_health(worker_id)
            
            if not healthy:
                logger.warning(f"🧟 Zombie detected: {worker_id} (PID={worker.pid})")
                await self._heal_zombie(worker_id)
                
    async def _heal_zombie(self, worker_id: str):
        """
        Heal a zombie worker by terminating and respawning its task.
        
        This is the core self-healing mechanism.
        """
        worker = self.worker_manager.active_workers.get(worker_id)
        if not worker:
            return
            
        task_id = worker.task_id
        tier = worker.tier
        
        # Log the healing event
        healing_event = {
            'timestamp': datetime.now(),
            'worker_id': worker_id,
            'task_id': task_id,
            'tier': tier.value,
            'action': 'heal_zombie'
        }
        self.healing_log.append(healing_event)
        
        # 1. Terminate the zombie
        logger.info(f"💊 Healing zombie: {worker_id}")
        await self.worker_manager.terminate_worker(worker_id)
        
        # 2. Mark task as failed in queue (will trigger retry logic)
        if task_id:
            await self.task_queue.fail_task(
                task_id,
                error=f"Worker {worker_id} became zombie and was terminated by SHIS"
            )
            
        logger.info(f"✅ Healed zombie: {worker_id} (task {task_id} will retry)")
        
    async def escalate_to_reasoner(self, failed_task_id: str, error: str):
        """
        Escalate a repeatedly failing task to a Reasoner for root cause analysis.
        
        This implements Error-Inversion (VIAGROWTH):
        - Instead of discarding failures, we learn from them
        - Reasoner analyzes why the task failed
        - Knowledge is captured for future prevention
        """
        logger.info(f"🔼 Escalating failed task {failed_task_id} to Reasoner for analysis")
        
        analysis_task = Task(
            type='root_cause_analysis',
            params={
                'failed_task_id': failed_task_id,
                'error': error,
                'healing_log': self.healing_log[-10:]  # Last 10 healing events
            },
            tier=TaskTier.REASONER,
            priority=8  # High priority
        )
        
        await self.task_queue.submit(analysis_task)
        
    async def get_health_report(self) -> Dict:
        """Generate a health report for the entire swarm"""
        total_workers = len(self.worker_manager.active_workers)
        healthy_count = 0
        
        for worker_id in self.worker_manager.active_workers:
            if await self.worker_manager.check_worker_health(worker_id):
                healthy_count += 1
                
        return {
            'total_workers': total_workers,
            'healthy': healthy_count,
            'unhealthy': total_workers - healthy_count,
            'health_percentage': (healthy_count / total_workers * 100) if total_workers > 0 else 100,
            'healing_events_total': len(self.healing_log),
            'healing_events_last_hour': len([
                e for e in self.healing_log 
                if (datetime.now() - e['timestamp']) < timedelta(hours=1)
            ])
        }


# Quick test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    async def test_shis():
        from worker_manager import WorkerManager
        from task_queue import TaskQueue
        
        worker_manager = WorkerManager()
        task_queue = TaskQueue()
        shis = SHIS(worker_manager, task_queue)
        
        # Start SHIS
        await shis.start()
        
        # Spawn a worker
        worker = await worker_manager.spawn_worker(TaskTier.WORKER, "test_task")
        
        # Simulate it becoming a zombie
        if worker:
            worker.status = "zombie"
            
        # Wait for SHIS to detect and heal
        await asyncio.sleep(10)
        
        # Check health report
        report = await shis.get_health_report()
        print(f"Health report: {report}")
        
        await shis.stop()
        
    asyncio.run(test_shis())
