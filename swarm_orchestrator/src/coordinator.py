#!/usr/bin/env python3
"""
Coordinator - Local Serverless AI Orchestrator
"Kubernetes for AI on your desk"

The always-running supervisor that implements Zero Waste Architecture.
"""

import asyncio
from typing import Dict, Any
import logging
import signal
import sys

from task_queue import TaskQueue, Task, TaskTier, TaskStatus
from worker_manager import WorkerManager
from shis import SHIS
from constitutional import ConstitutionalAI

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Coordinator:
    """
    The central brain of the MCP Swarm Orchestrator.
    
    Responsibilities:
    1. Monitor task queue continuously
    2. Analyze task complexity
    3. Route to appropriate tier
    4. Spawn workers on-demand
    5. Terminate workers on completion
    6. Enforce constitutional AI
    7. Maintain zero waste
    """
    
    def __init__(self):
        self.task_queue = TaskQueue()
        self.worker_manager = WorkerManager()
        self.shis = SHIS(self.worker_manager, self.task_queue)
        self.constitutional_ai = ConstitutionalAI()
        self.is_running = False
        self._active_tasks = {}  # worker_id -> task_id
        
        # Layer 13: Telemetry Sovereignty
        try:
            from telemetry_sovereignty import ProofEngine
            self.proof_engine = ProofEngine(self)
            self.telemetry_enabled = True
        except ImportError:
            logger.warning("⚠️ Telemetry sovereignty not available")
            self.proof_engine = None
            self.telemetry_enabled = False
        
        # Setup graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        logger.info("🛑 Shutdown signal received")
        asyncio.create_task(self.stop())
        
    async def start(self):
        """Start the coordinator"""
        self.is_running = True
        
        logger.info("=" * 70)
        logger.info("🚀 MCP SWARM ORCHESTRATOR - LOCAL SERVERLESS AI")
        logger.info("=" * 70)
        logger.info("📋 Architecture: 3-Tier Heterogeneous Swarm")
        logger.info("🛡️ Security: ISO-METRIC Constitutional AI (P=0 Violations)")
        logger.info("💊 Resilience: SHIS Autonomous Self-Healing")
        logger.info("♻️ Efficiency: Zero Waste (Spawn-on-Demand)")
        if self.telemetry_enabled:
            logger.info("📊 Telemetry: Sovereignty Proof Obligations (Layer 13)")
        logger.info("=" * 70)
        
        # Start SHIS
        await self.shis.start()
        
        # Start telemetry sovereignty
        if self.proof_engine:
            await self.proof_engine.start_monitoring()
            logger.info("📊 Telemetry Sovereignty monitoring 9 proof obligations")
        
        # Start main orchestration loop
        asyncio.create_task(self._orchestration_loop())
        
        logger.info("✅ Coordinator is running (Ctrl+C to stop)")

        
    async def stop(self):
        """Stop the coordinator gracefully"""
        logger.info("🛑 Stopping coordinator...")
        self.is_running = False
        
        # Stop SHIS
        await self.shis.stop()
        
        # Terminate all workers
        worker_ids = list(self.worker_manager.active_workers.keys())
        for worker_id in worker_ids:
            await self.worker_manager.terminate_worker(worker_id)
            
        logger.info("✅ Coordinator stopped")
        sys.exit(0)
        
    async def _orchestration_loop(self):
        """
        Main orchestration loop.
        
        This is where the magic happens:
        - Check queue for tasks
        - Spawn workers on-demand
        - Monitor task completion
        - Enforce Zero Waste
        """
        while self.is_running:
            try:
                # Process each tier
                for tier in TaskTier:
                    await self._process_tier(tier)
                    
                # Monitor active workers
                await self._monitor_active_workers()
                
                # Brief sleep to avoid busy loop
                await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"❌ Orchestration error: {e}")
                await asyncio.sleep(5)
                
    async def _process_tier(self, tier: TaskTier):
        """Process pending tasks for a specific tier"""
        # Get next task for this tier
        task = await self.task_queue.get_next_task(tier)
        
        if task:
            # Constitutional check
            action = {
                'type': task.type,
                'params': task.params,
                'intent': f"Processing {task.type} task for swarm operation"
            }
            
            passes, violation = self.constitutional_ai.check_action(action)
            
            if not passes:
                logger.error(f"🚫 Constitutional violation for task {task.id[:8]}")
                await self.task_queue.fail_task(
                    task.id,
                    error=f"Constitutional violation: {violation.reason}"
                )
                return
                
            # Spawn worker for this task
            worker = await self.worker_manager.spawn_worker(tier, task.id)
            
            if worker:
                self._active_tasks[worker.id] = task.id
                
                # Simulate task execution (in production, this would be actual inference)
                logger.info(f"⚙️ Worker {worker.id} executing task {task.id[:8]}")
                asyncio.create_task(self._execute_task(worker.id, task))
            else:
                # At capacity, requeue task
                task.status = TaskStatus.PENDING
                await self.task_queue.submit(task)
                
    async def _execute_task(self, worker_id: str, task: Task):
        """
        Execute a task (simulated for now).
        
        In production, this would interact with MLX/Ollama for actual inference.
        """
        try:
            # Check for poison pill - deterministic failure mode for testing
            if task.type == 'poison_pill' or task.params.get('always_fail'):
                logger.warning(f"☠️ Poison pill task detected: {task.id[:8]}")
                raise RuntimeError("Poison pill task designed to fail")
            
            # Simulate task execution time based on tier
            execution_time = {
                TaskTier.WORKER: 2,
                TaskTier.REASONER: 5,
                TaskTier.STRATEGIST: 10
            }[task.tier]
            
            await asyncio.sleep(execution_time)
            
            # Simulate result
            result = {
                'status': 'completed',
                'output': f'Task {task.type} completed successfully',
                'processing_time': execution_time
            }
            
            # Mark task as complete
            await self.task_queue.complete_task(task.id, result)
            
            # Terminate worker (Zero Waste)
            await self.worker_manager.terminate_worker(worker_id)
            
            if worker_id in self._active_tasks:
                del self._active_tasks[worker_id]
                
        except Exception as e:
            logger.error(f"❌ Task execution error: {e}")
            await self.task_queue.fail_task(task.id, str(e))
            await self.worker_manager.terminate_worker(worker_id)
            
    async def _monitor_active_workers(self):
        """Monitor active workers and update heartbeats"""
        for worker_id in list(self.worker_manager.active_workers.keys()):
            await self.worker_manager.update_heartbeat(worker_id)
            
    async def submit_task(self, task_dict: Dict[str, Any]) -> str:
        """
        Submit a task to the swarm.
        
        Public API for task submission.
        """
        task = Task(
            type=task_dict.get('type', 'unknown'),
            params=task_dict.get('params', {}),
            priority=task_dict.get('priority', 5)
        )
        
        return await self.task_queue.submit(task)
        
    async def get_status(self) -> Dict[str, Any]:
        """Get current status of the entire swarm"""
        queue_stats = await self.task_queue.get_stats()
        worker_stats = await self.worker_manager.get_all_stats()
        health_report = await self.shis.get_health_report()
        
        return {
            'queue': queue_stats,
            'workers': worker_stats,
            'health': health_report
        }


async def main():
    """Main entry point"""
    coordinator = Coordinator()
    await coordinator.start()
    
    # Example: Submit some test tasks
    await asyncio.sleep(2)
    
    logger.info("")
    logger.info("📥 Submitting example tasks...")
    
    # Simple scan task (Worker)
    await coordinator.submit_task({
        'type': 'code_scan',
        'params': {'file_count': 100},
        'priority': 5
    })
    
    # Analysis task (Reasoner)
    await coordinator.submit_task({
        'type': 'code_analysis',
        'params': {'requires_context': True},
        'priority': 7
    })
    
    # Keep running
    try:
        while True:
            # Print status every 10 seconds
            await asyncio.sleep(10)
            status = await coordinator.get_status()
            logger.info(f"📊 Status: {status['queue']['pending']} pending, {status['workers']['total_workers']} workers, {status['health']['health_percentage']:.0f}% healthy")
    except KeyboardInterrupt:
        await coordinator.stop()


if __name__ == "__main__":
    asyncio.run(main())
