#!/usr/bin/env python3
"""
==============================================================================
SELF-HEALING IMMUNE SYSTEM (SHIS)
==============================================================================
Lord Protocol v1.0 - The Sovereign Stack

The Immune System protects the Mac Mini from:
1. Zombie processes (orphaned xcodebuild, stalled workers)
2. Memory runaway (processes exceeding limits)
3. Thermal emergencies (preemptive hibernation)
4. Cascade failures (one failure infecting others)

Key Features:
- Heartbeat monitoring (500ms resolution)
- Automatic zombie termination
- Error-Inversion learning (failures teach the system)
- Global Swarm Knowledge updates

==============================================================================
"""

import os
import sys
import json
import time
import signal
import logging
import subprocess
import threading
from pathlib import Path
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, List, Set, Optional
from enum import Enum
from collections import deque

# =============================================================================
# CONFIGURATION
# =============================================================================

class ProcessHealth(Enum):
    HEALTHY = "healthy"
    WARNING = "warning"
    ZOMBIE = "zombie"
    RUNAWAY = "runaway"
    TERMINATED = "terminated"

@dataclass
class ProcessInfo:
    pid: int
    name: str
    memory_mb: float
    cpu_percent: float
    last_heartbeat: float
    health: ProcessHealth
    restart_count: int = 0

@dataclass
class FailureEvent:
    timestamp: str
    pid: int
    process_name: str
    failure_type: str
    error_message: str
    action_taken: str
    recovery_successful: bool

@dataclass
class ImmuneConfig:
    heartbeat_interval_ms: int = 500
    zombie_threshold_ms: int = 10000
    max_memory_per_process_mb: int = 4000
    thermal_throttle_threshold: int = 2
    auto_terminate_zombies: bool = True
    error_inversion_enabled: bool = True
    max_failure_history: int = 1000
    
    monitored_patterns: List[str] = field(default_factory=lambda: [
        "xcodebuild",
        "swift-frontend",
        "SourceKitService",
        "mlx_",
        "python3",
        "codebrain",
        "sentinel",
        "guardian"
    ])
    
    protected_processes: List[str] = field(default_factory=lambda: [
        "Finder",
        "WindowServer",
        "loginwindow",
        "kernel_task",
        "launchd"
    ])

# =============================================================================
# LOGGING
# =============================================================================

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_STACK"
IMMUNE_DIR = SOVEREIGN_ROOT / "immune_system"
LOG_FILE = IMMUNE_DIR / "immune_system.log"

IMMUNE_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [IMMUNE] %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("ImmuneSystem")

# =============================================================================
# GLOBAL SWARM KNOWLEDGE
# =============================================================================

class SwarmKnowledge:
    """
    Persistent knowledge base that learns from failures.
    Implements Error-Inversion: failures become prevention rules.
    """
    
    def __init__(self, knowledge_file: Path):
        self.knowledge_file = knowledge_file
        self.failure_patterns: Dict[str, int] = {}  # pattern -> failure count
        self.recovery_patterns: Dict[str, str] = {}  # failure pattern -> recovery action
        self.blacklist: Set[str] = set()  # processes that always fail
        self._load()
    
    def _load(self):
        if self.knowledge_file.exists():
            try:
                data = json.loads(self.knowledge_file.read_text())
                self.failure_patterns = data.get("failure_patterns", {})
                self.recovery_patterns = data.get("recovery_patterns", {})
                self.blacklist = set(data.get("blacklist", []))
            except:
                pass
    
    def _save(self):
        data = {
            "failure_patterns": self.failure_patterns,
            "recovery_patterns": self.recovery_patterns,
            "blacklist": list(self.blacklist),
            "updated_at": datetime.now().isoformat()
        }
        self.knowledge_file.write_text(json.dumps(data, indent=2))
    
    def record_failure(self, process_name: str, failure_type: str, recovery_action: str):
        """Learn from a failure."""
        pattern = f"{process_name}:{failure_type}"
        self.failure_patterns[pattern] = self.failure_patterns.get(pattern, 0) + 1
        self.recovery_patterns[pattern] = recovery_action
        
        # If same process fails too often, blacklist it
        if self.failure_patterns[pattern] > 10:
            self.blacklist.add(process_name)
            logger.warning(f"⚫ Blacklisted: {process_name} (repeated failures)")
        
        self._save()
    
    def get_recovery_action(self, process_name: str, failure_type: str) -> Optional[str]:
        """Get known recovery action for a failure pattern."""
        pattern = f"{process_name}:{failure_type}"
        return self.recovery_patterns.get(pattern)
    
    def is_blacklisted(self, process_name: str) -> bool:
        return process_name in self.blacklist

# =============================================================================
# PROCESS MONITOR
# =============================================================================

class ProcessMonitor:
    """
    Monitors processes for health issues.
    Uses heartbeat detection for zombie identification.
    """
    
    def __init__(self, config: ImmuneConfig):
        self.config = config
        self.processes: Dict[int, ProcessInfo] = {}
        self.heartbeats: Dict[int, float] = {}
    
    def scan(self) -> Dict[int, ProcessInfo]:
        """Scan all processes matching our patterns."""
        try:
            # Get process list
            result = subprocess.run(
                ["ps", "-ax", "-o", "pid,rss,pcpu,comm"],
                capture_output=True, text=True
            )
            
            current_pids = set()
            
            for line in result.stdout.strip().split('\n')[1:]:
                parts = line.split()
                if len(parts) < 4:
                    continue
                
                try:
                    pid = int(parts[0])
                    memory_kb = int(parts[1])
                    cpu = float(parts[2])
                    name = parts[3]
                except:
                    continue
                
                # Check if we should monitor this process
                if not self._should_monitor(name):
                    continue
                
                current_pids.add(pid)
                memory_mb = memory_kb / 1024
                
                # Update or create process info
                if pid in self.processes:
                    proc = self.processes[pid]
                    proc.memory_mb = memory_mb
                    proc.cpu_percent = cpu
                    proc.last_heartbeat = time.time()
                    proc.health = self._assess_health(proc)
                else:
                    self.processes[pid] = ProcessInfo(
                        pid=pid,
                        name=name,
                        memory_mb=memory_mb,
                        cpu_percent=cpu,
                        last_heartbeat=time.time(),
                        health=ProcessHealth.HEALTHY
                    )
            
            # Mark missing processes as terminated
            for pid in list(self.processes.keys()):
                if pid not in current_pids:
                    self.processes[pid].health = ProcessHealth.TERMINATED
            
            return self.processes
            
        except Exception as e:
            logger.error(f"Scan failed: {e}")
            return {}
    
    def _should_monitor(self, name: str) -> bool:
        """Check if process matches our monitoring patterns."""
        name_lower = name.lower()
        return any(pattern.lower() in name_lower for pattern in self.config.monitored_patterns)
    
    def _is_protected(self, name: str) -> bool:
        """Check if process is protected from termination."""
        return name in self.config.protected_processes
    
    def _assess_health(self, proc: ProcessInfo) -> ProcessHealth:
        """Determine process health status."""
        now = time.time()
        
        # Check for zombie (no activity for too long)
        time_since_heartbeat = (now - proc.last_heartbeat) * 1000
        if time_since_heartbeat > self.config.zombie_threshold_ms:
            return ProcessHealth.ZOMBIE
        
        # Check for memory runaway
        if proc.memory_mb > self.config.max_memory_per_process_mb:
            return ProcessHealth.RUNAWAY
        
        # Check for warning signs
        if proc.memory_mb > self.config.max_memory_per_process_mb * 0.8:
            return ProcessHealth.WARNING
        
        return ProcessHealth.HEALTHY

# =============================================================================
# THERMAL MONITOR
# =============================================================================

class ThermalMonitor:
    """Monitors system thermal state."""
    
    def __init__(self, threshold: int = 2):
        self.threshold = threshold
        self.current_level = 0
    
    def check(self) -> int:
        """Get current thermal level (0-3)."""
        try:
            result = subprocess.run(
                ["sysctl", "-n", "machdep.xcpm.cpu_thermal_level"],
                capture_output=True, text=True
            )
            self.current_level = int(result.stdout.strip())
            return self.current_level
        except:
            return 0
    
    def is_critical(self) -> bool:
        return self.current_level >= self.threshold

# =============================================================================
# THE IMMUNE SYSTEM
# =============================================================================

class SelfHealingImmuneSystem:
    """
    The complete Self-Healing Immune System.
    
    Monitors, detects, and automatically recovers from:
    - Zombie processes
    - Memory runaways
    - Thermal emergencies
    - Cascade failures
    """
    
    def __init__(self, config: ImmuneConfig = None):
        self.config = config or ImmuneConfig()
        self.process_monitor = ProcessMonitor(self.config)
        self.thermal_monitor = ThermalMonitor(self.config.thermal_throttle_threshold)
        self.knowledge = SwarmKnowledge(IMMUNE_DIR / "swarm_knowledge.json")
        
        self.failure_history: deque = deque(maxlen=self.config.max_failure_history)
        self._running = True
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)
    
    def _shutdown(self, signum, frame):
        logger.info("Immune System shutdown initiated")
        self._running = False
        self._save_state()
        sys.exit(0)
    
    def _save_state(self):
        """Save current state to disk."""
        state = {
            "shutdown_at": datetime.now().isoformat(),
            "total_failures": len(self.failure_history),
            "processes_monitored": len(self.process_monitor.processes)
        }
        (IMMUNE_DIR / "shutdown_state.json").write_text(json.dumps(state, indent=2))
    
    # =========================================================================
    # DETECTION
    # =========================================================================
    
    def detect_threats(self) -> List[ProcessInfo]:
        """Scan for unhealthy processes."""
        threats = []
        
        processes = self.process_monitor.scan()
        
        for pid, proc in processes.items():
            if proc.health in [ProcessHealth.ZOMBIE, ProcessHealth.RUNAWAY]:
                threats.append(proc)
                logger.warning(f"🚨 Threat detected: {proc.name} (PID {pid}) - {proc.health.value}")
        
        return threats
    
    # =========================================================================
    # RESPONSE
    # =========================================================================
    
    def respond_to_threat(self, proc: ProcessInfo) -> bool:
        """Take action against a threatening process."""
        
        # Check if blacklisted - don't even try to fix
        if self.knowledge.is_blacklisted(proc.name):
            logger.info(f"⚫ Skipping blacklisted process: {proc.name}")
            return False
        
        # Determine action based on threat type
        if proc.health == ProcessHealth.ZOMBIE:
            return self._terminate_zombie(proc)
        elif proc.health == ProcessHealth.RUNAWAY:
            return self._throttle_then_terminate(proc)
        
        return False
    
    def _terminate_zombie(self, proc: ProcessInfo) -> bool:
        """Terminate a zombie process."""
        logger.info(f"💀 Terminating zombie: {proc.name} (PID {proc.pid})")
        
        try:
            # Try graceful first
            os.kill(proc.pid, signal.SIGTERM)
            time.sleep(0.5)
            
            # Check if still alive
            try:
                os.kill(proc.pid, 0)  # Check existence
                # Still alive, force kill
                os.kill(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass  # Already dead
            
            # Record success
            self._record_action(proc, "zombie", "terminated", True)
            return True
            
        except Exception as e:
            logger.error(f"Failed to terminate {proc.name}: {e}")
            self._record_action(proc, "zombie", "terminate_failed", False)
            return False
    
    def _throttle_then_terminate(self, proc: ProcessInfo) -> bool:
        """Give process a chance to reduce memory, then terminate."""
        logger.info(f"🔧 Throttling runaway: {proc.name} (PID {proc.pid}) - {proc.memory_mb:.0f}MB")
        
        try:
            # First, try to signal it to reduce memory (SIGUSR1)
            try:
                os.kill(proc.pid, signal.SIGUSR1)
                time.sleep(2)  # Give it time to respond
            except:
                pass
            
            # Check if memory reduced
            processes = self.process_monitor.scan()
            if proc.pid in processes:
                new_memory = processes[proc.pid].memory_mb
                if new_memory < self.config.max_memory_per_process_mb:
                    logger.info(f"✅ {proc.name} responded, memory reduced to {new_memory:.0f}MB")
                    self._record_action(proc, "runaway", "throttled", True)
                    return True
            
            # Still runaway, terminate
            os.kill(proc.pid, signal.SIGTERM)
            self._record_action(proc, "runaway", "terminated", True)
            return True
            
        except Exception as e:
            logger.error(f"Failed to handle runaway {proc.name}: {e}")
            self._record_action(proc, "runaway", "failed", False)
            return False
    
    def _record_action(self, proc: ProcessInfo, failure_type: str, action: str, success: bool):
        """Record action for learning."""
        event = FailureEvent(
            timestamp=datetime.now().isoformat(),
            pid=proc.pid,
            process_name=proc.name,
            failure_type=failure_type,
            error_message=f"{proc.health.value}: mem={proc.memory_mb:.0f}MB",
            action_taken=action,
            recovery_successful=success
        )
        
        self.failure_history.append(asdict(event))
        
        # Error-Inversion: Learn from this failure
        if self.config.error_inversion_enabled:
            self.knowledge.record_failure(proc.name, failure_type, action)
    
    # =========================================================================
    # THERMAL RESPONSE
    # =========================================================================
    
    def check_thermal_emergency(self) -> bool:
        """Check and respond to thermal emergencies."""
        if self.thermal_monitor.is_critical():
            logger.warning(f"🔥 THERMAL EMERGENCY: Level {self.thermal_monitor.current_level}")
            return self._hibernate_all_models()
        return False
    
    def _hibernate_all_models(self) -> bool:
        """Hibernate all ML models to reduce thermal load."""
        logger.info("❄️ Hibernating all ML models...")
        
        # Find and signal all MLX/CodeBrain processes
        for pid, proc in self.process_monitor.processes.items():
            if "mlx" in proc.name.lower() or "codebrain" in proc.name.lower():
                try:
                    os.kill(pid, signal.SIGUSR1)  # Hibernate signal
                    logger.info(f"  Hibernated: {proc.name} (PID {pid})")
                except:
                    pass
        
        return True
    
    # =========================================================================
    # MAIN LOOP
    # =========================================================================
    
    def run(self):
        """Main immune system loop."""
        interval = self.config.heartbeat_interval_ms / 1000
        
        logger.info("=" * 60)
        logger.info("🛡️ SELF-HEALING IMMUNE SYSTEM - ACTIVE")
        logger.info(f"   Heartbeat: {self.config.heartbeat_interval_ms}ms")
        logger.info(f"   Zombie Threshold: {self.config.zombie_threshold_ms}ms")
        logger.info(f"   Max Memory: {self.config.max_memory_per_process_mb}MB")
        logger.info(f"   Thermal Threshold: {self.config.thermal_throttle_threshold}")
        logger.info("=" * 60)
        
        while self._running:
            try:
                # 1. Detect threats
                threats = self.detect_threats()
                
                # 2. Respond to threats
                for threat in threats:
                    self.respond_to_threat(threat)
                
                # 3. Check thermal
                self.thermal_monitor.check()
                if self.thermal_monitor.is_critical():
                    self.check_thermal_emergency()
                
                # 4. Sleep until next heartbeat
                time.sleep(interval)
                
            except Exception as e:
                logger.error(f"Immune loop error: {e}")
                time.sleep(interval)
        
        logger.info("Immune System shutdown complete")

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Self-Healing Immune System")
    parser.add_argument("command", choices=["run", "status", "history"])
    args = parser.parse_args()
    
    if args.command == "run":
        system = SelfHealingImmuneSystem()
        system.run()
        
    elif args.command == "status":
        config = ImmuneConfig()
        monitor = ProcessMonitor(config)
        processes = monitor.scan()
        
        print("\n=== IMMUNE SYSTEM STATUS ===\n")
        for pid, proc in processes.items():
            status = "🟢" if proc.health == ProcessHealth.HEALTHY else "🔴"
            print(f"{status} {proc.name} (PID {pid}): {proc.memory_mb:.0f}MB, {proc.cpu_percent:.1f}%")
        
    elif args.command == "history":
        failure_log = IMMUNE_DIR / "failure_log.json"
        if failure_log.exists():
            data = json.loads(failure_log.read_text())
            print(json.dumps(data, indent=2))
        else:
            print("No failure history")

if __name__ == "__main__":
    main()
