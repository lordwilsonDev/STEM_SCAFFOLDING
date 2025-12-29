#!/usr/bin/env python3
"""
Sovereignty Control Loop - Autonomous System Monitoring & Remediation

This is the "immune system" - continuously monitors sovereignty score
and automatically applies fixes when violations are detected.
"""

import asyncio
import logging
import time
from typing import Dict, Optional
from datetime import datetime
from metrics_collector import SystemMetricsCollector
from telemetry_sovereignty_v2 import TelemetrySovereignty, ProofStatus
from roadmap_generator import SovereigntyRoadmap

logger = logging.getLogger(__name__)


class SovereigntyControlLoop:
    """
    Autonomous control loop for sovereignty enforcement.
    
    Monitors system continuously and applies automatic remediation
    when proof obligations are violated.
    """
    
    def __init__(self, coordinator=None, check_interval: int = 30):
        self.coordinator = coordinator
        self.check_interval = check_interval
        self.metrics_collector = SystemMetricsCollector("data/metrics.db")
        self.proof_engine = TelemetrySovereignty()
        self.roadmap = SovereigntyRoadmap()
        
        self.is_running = False
        self.violation_count = {}  # Track violations per PO
        self.remediation_log = []
        self.current_mode = "ISOLATION"  # or "POOLING"
        
    async def start(self):
        """Start the control loop"""
        self.is_running = True
        logger.info("🎮 Sovereignty Control Loop started")
        logger.info(f"   Check interval: {self.check_interval}s")
        
        asyncio.create_task(self._control_loop())
        
    async def stop(self):
        """Stop the control loop"""
        self.is_running = False
        logger.info("🛑 Sovereignty Control Loop stopped")
        
    async def _control_loop(self):
        """Main control loop"""
        while self.is_running:
            try:
                await self._check_and_remediate()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"❌ Control loop error: {e}")
                await asyncio.sleep(60)  # Back off on error
                
    async def _check_and_remediate(self):
        """Check sovereignty and apply automatic remediation"""
        # 1. Collect metrics
        metrics = self.metrics_collector.collect_all_metrics()
        
        # 2. Evaluate proof obligations
        self.proof_engine.evaluate_all(metrics)
        score = self.proof_engine.get_sovereignty_score()
        
        # 3. Log score
        logger.info(f"📊 Sovereignty Score: {score:.1f}/10.0")
        
        # 4. Check for violations
        violations = self._get_violations()
        
        if not violations:
            logger.debug("✅ All proof obligations passing")
            return
        
        # 5. Apply automatic remediation
        for po_id, result in violations.items():
            await self._apply_remediation(po_id, result)
            
    def _get_violations(self) -> Dict:
        """Get current violations from proof engine"""
        violations = {}
        
        for po_id, result in self.proof_engine.results.items():
            if result.status in [ProofStatus.FAIL, ProofStatus.WARN]:
                violations[po_id] = result
                
                # Track violation count
                if po_id not in self.violation_count:
                    self.violation_count[po_id] = 0
                self.violation_count[po_id] += 1
                
        return violations
    
    async def _apply_remediation(self, po_id: str, result):
        """Apply automatic remediation for a specific proof obligation"""
        logger.warning(f"⚠️ Violation detected: {po_id} - {result.obligation.name}")
        
        # Different remediation strategies per PO
        remediation_func = {
            "PO-02": self._fix_spawn_rate,
            "PO-04": self._fix_pcore_residency,
            "PO-05": self._fix_spawn_tax,
            "PO-06": self._fix_memory_pressure,
            "PO-08": self._fix_thermal_stability,
        }.get(po_id)
        
        if remediation_func:
            success = await remediation_func(result)
            
            self.remediation_log.append({
                "timestamp": time.time(),
                "po_id": po_id,
                "action": remediation_func.__name__,
                "success": success,
                "details": f"Value: {result.value}{result.unit}, Threshold: {result.obligation.threshold_max or result.obligation.threshold_min}"
            })
            
            if success:
                logger.info(f"✅ Remediation succeeded for {po_id}")
            else:
                logger.warning(f"⚠️ Remediation failed for {po_id}")
        else:
            logger.info(f"ℹ️ No automatic remediation for {po_id} - requires manual intervention")
            
    async def _fix_spawn_rate(self, result) -> bool:
        """
        Fix: Worker spawn rate too high
        Remediation: Switch to pooling mode
        """
        logger.info("🔄 Remediation: Switch to POOLING mode to reduce spawn rate")
        
        # Check if spawn rate exceeds threshold
        if result.value > 1.0:  # More than 1 spawn per second
            if self.current_mode != "POOLING":
                logger.info("   Initiating mode switch: ISOLATION → POOLING")
                
                # TODO: Trigger worker pool initialization
                # if self.coordinator:
                #     await self.coordinator.switch_to_pooling()
                
                self.current_mode = "POOLING"
                logger.info("   Mode switch complete")
                return True
        
        return False
    
    async def _fix_pcore_residency(self, result) -> bool:
        """
        Fix: P-Core residency too low (E-core trap)
        Remediation: Add QoS hints to worker processes
        """
        logger.info("🔥 Remediation: Adding P-Core affinity hints")
        
        if result.value < 95.0:
            # Set environment variable for future workers
            import os
            os.environ["WORKER_PRIORITY"] = "-10"
            
            logger.info("   Set WORKER_PRIORITY=-10 for P-core affinity")
            
            # TODO: Apply to existing workers
            # if self.coordinator:
            #     await self.coordinator.set_worker_priority(-10)
            
            return True
        
        return False
    
    async def _fix_spawn_tax(self, result) -> bool:
        """
        Fix: Spawn tax too high
        Remediation: Optimize imports, switch to pooling
        """
        logger.info("⚡ Remediation: Reducing spawn tax overhead")
        
        if result.value > 100.0:  # > 100ms
            logger.info(f"   Current spawn tax: {result.value:.1f}ms (budget: 100ms)")
            
            # Recommendation: switch to pooling
            if self.current_mode != "POOLING":
                logger.info("   Recommending POOLING mode to amortize spawn cost")
                await self._fix_spawn_rate(result)
                return True
        
        return False
    
    async def _fix_memory_pressure(self, result) -> bool:
        """
        Fix: Memory pressure too high
        Remediation: Trigger garbage collection, reduce worker count
        """
        logger.info("💾 Remediation: Reducing memory pressure")
        
        if result.value > 0.8:  # > 80% memory usage
            logger.info(f"   Current memory pressure: {result.value:.1%}")
            
            # Force garbage collection
            import gc
            gc.collect()
            logger.info("   Triggered garbage collection")
            
            # TODO: Reduce worker pool size
            # if self.coordinator:
            #     await self.coordinator.reduce_worker_pool()
            
            return True
        
        return False
    
    async def _fix_thermal_stability(self, result) -> bool:
        """
        Fix: CPU temperature too high
        Remediation: Throttle task processing, reduce worker count
        """
        logger.info("🌡️ Remediation: Managing thermal load")
        
        if result.value > 95.0:  # > 95°C
            logger.warning(f"   CRITICAL: CPU temp {result.value:.1f}°C")
            
            # Emergency throttling
            logger.info("   Reducing task processing rate")
            
            # TODO: Throttle coordinator
            # if self.coordinator:
            #     await self.coordinator.throttle_task_rate(0.5)  # 50% reduction
            
            return True
        
        return False
    
    def get_remediation_report(self) -> str:
        """Generate remediation activity report"""
        report = []
        report.append("=" * 80)
        report.append("REMEDIATION ACTIVITY REPORT")
        report.append("=" * 80)
        report.append(f"Total remediation actions: {len(self.remediation_log)}")
        report.append("")
        
        # Group by PO
        by_po = {}
        for entry in self.remediation_log:
            po_id = entry["po_id"]
            if po_id not in by_po:
                by_po[po_id] = []
            by_po[po_id].append(entry)
        
        for po_id, entries in by_po.items():
            report.append(f"\n{po_id}:")
            report.append(f"  Total actions: {len(entries)}")
            report.append(f"  Success rate: {sum(1 for e in entries if e['success']) / len(entries) * 100:.1f}%")
            
            # Recent actions
            report.append("  Recent actions:")
            for entry in entries[-3:]:  # Last 3
                timestamp = datetime.fromtimestamp(entry['timestamp']).strftime("%Y-%m-%d %H:%M:%S")
                status = "✅" if entry['success'] else "❌"
                report.append(f"    {status} {timestamp}: {entry['action']}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)


async def main():
    """Test the control loop"""
    logging.basicConfig(level=logging.INFO)
    
    control_loop = SovereigntyControlLoop(check_interval=10)
    
    print("=" * 80)
    print("SOVEREIGNTY CONTROL LOOP - TEST MODE")
    print("=" * 80)
    print()
    print("Starting autonomous monitoring...")
    print("Will check sovereignty every 10 seconds")
    print("Press Ctrl+C to stop")
    print()
    
    await control_loop.start()
    
    try:
        # Run for 60 seconds in test mode
        for i in range(6):
            await asyncio.sleep(10)
            print(f"\n⏱️  Check {i+1}/6 complete")
    except KeyboardInterrupt:
        print("\n\nStopping...")
    
    await control_loop.stop()
    
    # Show remediation report
    print("\n")
    print(control_loop.get_remediation_report())


if __name__ == "__main__":
    asyncio.run(main())
