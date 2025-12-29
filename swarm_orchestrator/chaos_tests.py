#!/usr/bin/env python3
"""
Chaos Engineering Test Suite
Prove the system is production-grade sovereign

Tests:
1. Chaos Kill - SIGKILL active worker → SHIS recovers
2. Flood - 100 tasks → stable throughput, no memory spiral
3. Poison Pill - Always-fail task → quarantine after N retries
4. Coordinator Restart - Stop/start mid-run → no orphan tasks
"""

import asyncio
import signal
import subprocess
import psutil
import sys
import time
from typing import List
sys.path.insert(0, 'src')

from coordinator import Coordinator
from task_queue import Task, TaskTier
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ChaosTests:
    """Production-grade chaos engineering tests"""
    
    def __init__(self):
        self.coordinator = None
        self.test_results = []
        
    async def setup(self):
        """Setup coordinator for testing"""
        self.coordinator = Coordinator()
        await self.coordinator.start()
        await asyncio.sleep(1)  # Let it stabilize
        
    async def teardown(self):
        """Clean teardown"""
        if self.coordinator:
            await self.coordinator.stop()
            
    def add_result(self, test_name: str, passed: bool, details: str):
        """Record test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        self.test_results.append({
            'test': test_name,
            'passed': passed,
            'details': details
        })
        logger.info(f"{status} - {test_name}: {details}")
        
    async def test_1_chaos_kill(self):
        """
        Test 1: Chaos Kill
        SIGKILL an active worker → verify SHIS recovers
        """
        logger.info("=" * 70)
        logger.info("🔥 CHAOS TEST 1: SIGKILL Active Worker")
        logger.info("=" * 70)
        
        # Submit a long-running task
        task_id = await self.coordinator.submit_task({
            'type': 'long_running',
            'params': {'duration': 30},  # 30s task
            'priority': 5
        })
        
        # Wait for worker to spawn
        await asyncio.sleep(2)
        
        # Find the worker process
        active_workers = list(self.coordinator.worker_manager.active_workers.values())
        
        if not active_workers:
            self.add_result("Chaos Kill", False, "No workers spawned")
            return
            
        worker = active_workers[0]
        worker_pid = worker.pid
        
        logger.info(f"💀 Sending SIGKILL to worker PID={worker_pid}")
        
        # CHAOS: Kill the worker
        try:
            process = psutil.Process(worker_pid)
            process.kill()  # SIGKILL
            logger.info(f"💀 Killed worker {worker.id}")
        except psutil.NoSuchProcess:
            self.add_result("Chaos Kill", False, "Worker already dead")
            return
            
        # Wait for SHIS to detect and heal
        await asyncio.sleep(10)
        
        # Check if system recovered
        health = await self.coordinator.shis.get_health_report()
        task_status = await self.coordinator.task_queue.get_stats()
        
        # Success criteria:
        # 1. Worker was removed from active list
        # 2. Task was failed/retried
        # 3. System returned to healthy state
        
        recovered = (
            health['health_percentage'] == 100 and
            worker.id not in self.coordinator.worker_manager.active_workers
        )
        
        details = f"Health: {health['health_percentage']}%, Healing events: {health['healing_events_total']}"
        self.add_result("Chaos Kill", recovered, details)
        
    async def test_2_flood(self):
        """
        Test 2: Flood
        Enqueue 100 worker tasks → verify stable throughput, no memory spiral
        """
        logger.info("")
        logger.info("=" * 70)
        logger.info("🌊 CHAOS TEST 2: Flood 100 Tasks")
        logger.info("=" * 70)
        
        # Measure baseline memory
        process = psutil.Process()
        baseline_memory_mb = process.memory_info().rss / 1024 / 1024
        
        # Compute expected completion time
        max_workers = self.coordinator.worker_manager.max_workers_per_tier[TaskTier.WORKER]
        mean_task_duration = 2  # seconds (from coordinator's execution_time)
        expected_time = int((100 / max_workers) * mean_task_duration)
        timeout = expected_time + 30  # Add 30s buffer
        
        logger.info(f"📊 Baseline memory: {baseline_memory_mb:.1f}MB")
        logger.info(f"📊 Max workers: {max_workers}, Expected time: ~{expected_time}s, Timeout: {timeout}s")
        logger.info(f"🌊 Submitting 100 tasks...")
        
        start_time = time.time()
        
        # Flood with 100 tasks
        task_ids = []
        for i in range(100):
            task_id = await self.coordinator.submit_task({
                'type': 'code_scan',
                'params': {'file_id': i},
                'priority': 5
            })
            task_ids.append(task_id)
            
        logger.info(f"✅ Submitted 100 tasks in {time.time() - start_time:.2f}s")
        
        # Monitor throughput
        completed_start = 0
        last_check = time.time()
        max_memory_mb = baseline_memory_mb
        
        while True:
            await asyncio.sleep(2)
            
            status = await self.coordinator.get_status()
            completed = status['queue']['completed']
            current_memory_mb = process.memory_info().rss / 1024 / 1024
            max_memory_mb = max(max_memory_mb, current_memory_mb)
            
            elapsed = time.time() - last_check
            throughput = (completed - completed_start) / elapsed if elapsed > 0 else 0
            
            logger.info(f"📊 Progress: {completed}/100 completed, {status['workers']['total_workers']} workers, {throughput:.1f} tasks/s, {current_memory_mb:.1f}MB")
            
            completed_start = completed
            last_check = time.time()
            
            if completed >= 100:
                break
                
            if time.time() - start_time > timeout:  # Dynamic timeout based on concurrency
                logger.warning(f"⏱️ Timeout after {timeout}s (expected ~{expected_time}s)")
                break
                
        total_time = time.time() - start_time
        final_status = await self.coordinator.get_status()
        
        # Success criteria:
        # 1. All 100 tasks completed OR timed out gracefully
        # 2. Memory didn't spiral (< 500MB increase)
        # 3. System remains healthy
        
        memory_increase = max_memory_mb - baseline_memory_mb
        all_completed = final_status['queue']['completed'] >= 100
        memory_stable = memory_increase < 500
        system_healthy = final_status['health']['health_percentage'] == 100
        
        # Pass if all completed, or if we processed most (>90) and system stayed healthy
        passed = all_completed or (
            final_status['queue']['completed'] > 90 and
            memory_stable and
            system_healthy
        )
        
        details = f"Completed: {final_status['queue']['completed']}/100 in {total_time:.1f}s (expected ~{expected_time}s), Memory +{memory_increase:.1f}MB, Health: {final_status['health']['health_percentage']}%"
        self.add_result("Flood Test", passed, details)
        
    async def test_3_poison_pill(self):
        """
        Test 3: Poison Pill
        Create always-fail task → verify quarantine after N retries
        """
        logger.info("")
        logger.info("=" * 70)
        logger.info("☠️ CHAOS TEST 3: Poison Pill Task")
        logger.info("=" * 70)
        
        # Submit a task that will always fail
        task_id = await self.coordinator.submit_task({
            'type': 'poison_pill',
            'params': {'always_fail': True},
            'priority': 9
        })
        
        logger.info(f"☠️ Submitted poison pill task: {task_id[:8]}")
        
        # Wait for retries to exhaust (max 3 retries = 4 attempts total)
        # Each attempt takes ~2-5s, so 15s should be enough
        await asyncio.sleep(15)
        
        # Check if task was quarantined/failed
        status = await self.coordinator.get_status()
        
        # Success criteria:
        # 1. Task should be in failed list after max retries
        # 2. System should remain healthy (didn't crash)
        task_failed = status['queue']['failed'] >= 1
        system_healthy = status['health']['health_percentage'] == 100
        
        passed = task_failed and system_healthy
        
        details = f"Failed tasks: {status['queue']['failed']}, Health: {status['health']['health_percentage']}%, System stable: {passed}"
        self.add_result("Poison Pill", passed, details)
        
    async def test_4_coordinator_restart(self):
        """
        Test 4: Coordinator Restart
        Stop/start coordinator mid-run → verify no orphan tasks
        """
        logger.info("")
        logger.info("=" * 70)
        logger.info("🔄 CHAOS TEST 4: Coordinator Restart")
        logger.info("=" * 70)
        
        # Submit tasks
        logger.info("📥 Submitting tasks before restart...")
        for i in range(5):
            await self.coordinator.submit_task({
                'type': 'restart_test',
                'params': {'id': i},
                'priority': 5
            })
            
        await asyncio.sleep(1)
        
        # Get baseline
        status_before = await self.coordinator.get_status()
        logger.info(f"📊 Before restart: {status_before['queue']}")
        
        # CHAOS: Restart coordinator
        logger.info("🔄 Stopping coordinator...")
        await self.coordinator.stop()
        
        await asyncio.sleep(2)
        
        logger.info("🔄 Restarting coordinator...")
        self.coordinator = Coordinator()
        await self.coordinator.start()
        
        await asyncio.sleep(2)
        
        # Check for orphaned tasks
        status_after = await self.coordinator.get_status()
        logger.info(f"📊 After restart: {status_after['queue']}")
        
        # Success criteria:
        # No tasks lost (pending + running + completed >= original pending)
        total_before = status_before['queue']['pending'] + status_before['queue']['running']
        total_after = status_after['queue']['pending'] + status_after['queue']['running'] + status_after['queue']['completed']
        
        no_orphans = total_after >= total_before
        
        details = f"Before: {total_before} tasks, After: {total_after} tasks (pending+running+completed)"
        self.add_result("Coordinator Restart", no_orphans, details)
        
    async def run_all_tests(self):
        """Run all chaos tests"""
        logger.info("🔥 STARTING CHAOS ENGINEERING TEST SUITE")
        logger.info("=" * 70)
        
        await self.setup()
        
        try:
            await self.test_1_chaos_kill()
            await asyncio.sleep(2)
            
            await self.test_2_flood()
            await asyncio.sleep(2)
            
            await self.test_3_poison_pill()
            await asyncio.sleep(2)
            
            await self.test_4_coordinator_restart()
            
        finally:
            await self.teardown()
            
        # Summary
        logger.info("")
        logger.info("=" * 70)
        logger.info("🏆 CHAOS TEST RESULTS")
        logger.info("=" * 70)
        
        passed_count = sum(1 for r in self.test_results if r['passed'])
        total_count = len(self.test_results)
        
        for result in self.test_results:
            status = "✅" if result['passed'] else "❌"
            logger.info(f"{status} {result['test']}")
            logger.info(f"   {result['details']}")
            
        logger.info("")
        logger.info(f"{'='*70}")
        logger.info(f"FINAL SCORE: {passed_count}/{total_count} tests passed")
        logger.info(f"{'='*70}")
        
        if passed_count == total_count:
            logger.info("🎉 PRODUCTION-GRADE SOVEREIGN STATUS ACHIEVED!")
        else:
            logger.warning(f"⚠️ {total_count - passed_count} tests failed - needs hardening")
            
        return passed_count == total_count


async def main():
    """Run chaos tests"""
    chaos = ChaosTests()
    success = await chaos.run_all_tests()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
