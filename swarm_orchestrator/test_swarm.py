#!/usr/bin/env python3
"""
Quick test to verify the coordinator is working
"""

import asyncio
import sys
sys.path.insert(0, 'src')

from coordinator import Coordinator

async def test_coordinator():
    print("🧪 Testing MCP Swarm Orchestrator...")
    print("")
    
    coordinator = Coordinator()
    await coordinator.start()
    
    # Wait for initialization
    await asyncio.sleep(2)
    
    # Submit test tasks
    print("📥 Submitting test tasks...")
    
    task1 = await coordinator.submit_task({
        'type': 'code_scan',
        'params': {'file_count': 100},
        'priority': 5
    })
    print(f"✅ Submitted task 1: {task1[:8]}")
    
    task2 = await coordinator.submit_task({
        'type': 'code_analysis',
        'params': {'requires_context': True},
        'priority': 7
    })
    print(f"✅ Submitted task 2: {task2[:8]}")
    
    # Wait and check status
    print("")
    print("⏳ Waiting for tasks to process...")
    await asyncio.sleep(15)
    
    status = await coordinator.get_status()
    print("")
    print("📊 Final Status:")
    print(f"  Pending: {status['queue']['pending']}")
    print(f"  Running: {status['queue']['running']}")
    print(f"  Completed: {status['queue']['completed']}")
    print(f"  Workers: {status['workers']['total_workers']}")
    print(f"  Health: {status['health'].get('health_percentage', 100):.0f}%")
    print("")
    print("✅ Test complete!")
    
    await coordinator.stop()

if __name__ == "__main__":
    asyncio.run(test_coordinator())
