#!/usr/bin/env python3
"""
Quick test with telemetry sovereignty integrated
"""

import asyncio
import sys
sys.path.insert(0, 'src')

from coordinator import Coordinator

async def test_with_telemetry():
    print("🧪 Testing Swarm with Telemetry Sovereignty...")
    print("")
    
    coordinator = Coordinator()
    await coordinator.start()
    
    # Wait for initialization
    await asyncio.sleep(2)
    
    # Submit test tasks
    print("📥 Submitting test tasks...")
    
    for i in range(5):
        await coordinator.submit_task({
            'type': 'code_scan',
            'params': {'file_id': i},
            'priority': 5
        })
    
    # Wait for tasks to process
    print("⏳ Waiting for tasks to process...")
    await asyncio.sleep(15)
    
    # Generate sovereignty report
    if coordinator.proof_engine:
        print("")
        print("="*70)
        print(coordinator.proof_engine.generate_report())
        print("="*70)
        
        score = coordinator.proof_engine.get_sovereignty_score()
        print(f"\n🏆 Final Sovereignty Score: {score:.1f}/10.0")
        
        if score >= 9.0:
            print("✅ PRODUCTION-GRADE SOVEREIGNTY ACHIEVED!")
        elif score >= 7.0:
            print("✅ Acceptable sovereignty for staging/dev")
        else:
            print("⚠️ Sovereignty score below 7.0 - needs hardening")
    
    await coordinator.stop()

if __name__ == "__main__":
    asyncio.run(test_with_telemetry())
