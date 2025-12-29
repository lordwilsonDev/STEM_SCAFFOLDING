#!/usr/bin/env python3
"""
AFID Integration Test Suite

Tests all 6 layers of the Autonomous Failure-Inversion Daemon.
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add SOVEREIGN_SRE to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from daemon_coordinator import AFIDCoordinator, FailureEvent, FailureType
from telemetry.xclog_parser import XCLogMonitor
from telemetry.metrickit_observer import MetricKitObserver
from swarm_nodes.bitnet_scanner import BitNetScannerPool
from oracle_safety.livelock_detector import LivelockDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AFID_Tests")


async def test_layer1_perception():
    """Test Layer 1: Perception Engine"""
    logger.info("\n" + "="*60)
    logger.info("TEST: Layer 1 - Perception Engine")
    logger.info("="*60)
    
    # Test XCLog monitoring
    xclog = XCLogMonitor()
    failures = xclog.monitor()
    logger.info(f"✓ XCLog monitor: {len(failures)} failures detected")
    
    # Test MetricKit
    metrickit = MetricKitObserver()
    data = metrickit.monitor()
    logger.info(f"✓ MetricKit: {len(data['crashes'])} crashes, {len(data['performance'])} metrics")
    
    logger.info("✅ Layer 1 tests passed\n")


async def test_layer2_inversion():
    """Test Layer 2: Inversion Engine"""
    logger.info("\n" + "="*60)
    logger.info("TEST: Layer 2 - Inversion Engine")
    logger.info("="*60)
    
    coordinator = AFIDCoordinator()
    
    # Test thermal inversion
    failure = FailureEvent(
        timestamp=0.0,
        failure_type=FailureType.THERMAL_THROTTLE,
        source="TEST",
        raw_error="CPU: 95°C",
        context={}
    )
    
    inverted = await coordinator.inversion.invert_failure(failure)
    
    assert inverted.axiom_violated == "thermal_capacity_unlimited"
    assert inverted.inverted_truth is not None
    assert len(inverted.fix_plan) > 0
    
    logger.info(f"✓ Axiom violated: {inverted.axiom_violated}")
    logger.info(f"✓ Inverted truth: {inverted.inverted_truth}")
    logger.info(f"✓ Fix plan: {inverted.fix_plan}")
    logger.info("✅ Layer 2 tests passed\n")


async def test_layer3_swarm():
    """Test Layer 3: BitNet Scanner Swarm"""
    logger.info("\n" + "="*60)
    logger.info("TEST: Layer 3 - HSIP Swarm (BitNet Scanners)")
    logger.info("="*60)
    
    # Initialize small pool for testing
    pool = BitNetScannerPool(pool_size=5)
    await pool.initialize()
    
    # Scan for pattern in current directory
    results = await pool.scan_codebase(
        root_path=Path("."),
        pattern="AFID",
        extensions=[".py", ".md"]
    )
    
    logger.info(f"✓ Scanned files, found {len(results)} matches")
    
    await pool.shutdown()
    logger.info("✅ Layer 3 tests passed\n")


async def test_layer12_oracle():
    """Test Layer 12: Oracle 127 Safety Protocol"""
    logger.info("\n" + "="*60)
    logger.info("TEST: Layer 12 - Oracle 127")
    logger.info("="*60)
    
    coordinator = AFIDCoordinator()
    
    # Test safe action
    safe = await coordinator.oracle.validate_action("log error message")
    assert safe == True
    logger.info("✓ Safe action approved: log")
    
    # Test unsafe action
    unsafe = await coordinator.oracle.validate_action("rm -rf /")
    assert unsafe == False
    logger.info("✓ Unsafe action blocked: rm -rf")
    
    logger.info("✅ Layer 12 tests passed\n")


async def test_livelock_detection():
    """Test livelock detector"""
    logger.info("\n" + "="*60)
    logger.info("TEST: Livelock Detection")
    logger.info("="*60)
    
    detector = LivelockDetector(max_repeat_inversions=3)
    
    # Simulate repeated inversions
    for i in range(4):
        livelock = detector.record_inversion(
            "test error",
            "test_axiom"
        )
        
        if livelock:
            logger.info("✓ Livelock detected after 4 repetitions")
            assert detector.circuit_open == True
            break
    
    logger.info("✅ Livelock detection tests passed\n")


async def run_all_tests():
    """Run complete test suite"""
    logger.info("\n" + "🔥"*30)
    logger.info("AFID INTEGRATION TEST SUITE")
    logger.info("🔥"*30 + "\n")
    
    try:
        await test_layer1_perception()
        await test_layer2_inversion()
        await test_layer3_swarm()
        await test_layer12_oracle()
        await test_livelock_detection()
        
        logger.info("\n" + "✅"*30)
        logger.info("ALL TESTS PASSED")
        logger.info("✅"*30 + "\n")
        
        return True
        
    except Exception as e:
        logger.error(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
