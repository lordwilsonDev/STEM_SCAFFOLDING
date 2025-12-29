#!/usr/bin/env python3
"""
==============================================================================
ENERGY CIRCUIT BREAKER - Core Daemon
==============================================================================
Lord Protocol v1.0

A user-space hypervisor for the M1 Xcode/MLX Stack
- Monitors thermal pressure and memory usage
- Dynamically throttles via taskpolicy
- Triggers graceful hibernation of MLX processes
- Preserves state across trips

The Circuit Breaker optimizes for:
1. CONTEXT PRESERVATION - Never lose the conversation
2. THERMAL SURVIVAL - Keep the chip alive
3. SERIAL EXCLUSIVITY - Build OR Inference, not both

==============================================================================
"""

import time
import subprocess
import os
import signal
import logging
import json
from datetime import datetime
from pathlib import Path
from enum import Enum
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict

# =============================================================================
# CONFIGURATION
# =============================================================================

class Config:
    # === Thresholds ===
    THRESHOLD_MEM_WARN = 70.0       # Percentage - Begin throttling
    THRESHOLD_MEM_CRIT = 85.0       # Percentage - Trip the breaker
    THRESHOLD_THERMAL_TRIP = ["Serious", "Critical"]  # Thermal states that trip
    
    # === Polling ===
    POLL_INTERVAL = 5               # Seconds between checks
    
    # === Paths ===
    THERMAL_SENSOR_FILE = Path("/tmp/energy_breaker_thermal_signal")
    MLX_PID_FILE = Path("/tmp/codebrain.pid")
    STATE_FILE = Path.home() / ".cache" / "energy_breaker" / "daemon_state.json"
    LOG_FILE = Path.home() / ".cache" / "energy_breaker" / "daemon.log"
    
    # === Process Names ===
    PROC_XCODE = ["SourceKitService", "swift-frontend", "clang"]
    PROC_MLX = ["mlx_lm", "python3"]  # Filter by port check
    
    # === Ports ===
    CODEBRAIN_PORT = 8080
    
    @classmethod
    def ensure_dirs(cls):
        cls.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

# =============================================================================
# DATA TYPES
# =============================================================================

class BreakerState(Enum):
    NOMINAL = "nominal"      # All systems go
    WARNING = "warning"      # Throttling active
    DEGRADED = "degraded"    # Zero Entropy: Warming shadow model
    TRIPPED = "tripped"      # Circuit broken, MLX hibernated
    FAILOVER = "failover"    # Zero Entropy: Running on backup model

@dataclass
class SystemSnapshot:
    timestamp: str
    thermal_pressure: str
    memory_pressure: float
    breaker_state: str
    xcode_pids: List[int]
    mlx_pid: Optional[int]
    actions_taken: List[str]

@dataclass
class BreakerMetrics:
    total_trips: int = 0
    total_throttle_events: int = 0
    last_trip_time: Optional[str] = None
    last_resume_time: Optional[str] = None
    session_start: str = ""
    
    def to_dict(self):
        return asdict(self)
    
    @classmethod
    def from_dict(cls, d):
        return cls(**d) if d else cls()

# =============================================================================
# LOGGING
# =============================================================================

Config.ensure_dirs()

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("CircuitBreaker")

# =============================================================================
# SENSOR FUNCTIONS
# =============================================================================

def get_thermal_status() -> str:
    """
    Reads thermal pressure from the sensor proxy file.
    The proxy runs as root via LaunchDaemon, writing powermetrics output.
    """
    try:
        if not Config.THERMAL_SENSOR_FILE.exists():
            return "Nominal"
        
        with open(Config.THERMAL_SENSOR_FILE, "r") as f:
            lines = f.readlines()
            if not lines:
                return "Nominal"
            
            # Parse: "Current pressure level: Nominal"
            last_line = lines[-1].strip()
            if ": " in last_line:
                return last_line.split(": ")[-1]
            return "Nominal"
            
    except Exception as e:
        logger.debug(f"Thermal read failed: {e}")
        return "Nominal"

def get_memory_pressure() -> float:
    """
    Calculates memory pressure percentage using vm_stat.
    
    Formula:
    Pressure = (Active + Wired + Compressed) / Total RAM
    """
    try:
        # Get page size
        page_size = 16384  # M1 uses 16KB pages
        
        # Parse vm_stat
        result = subprocess.run(
            ["vm_stat"],
            capture_output=True,
            text=True
        )
        
        stats = {}
        for line in result.stdout.split('\n'):
            if ':' in line:
                key, value = line.split(':')
                # Remove trailing period and convert
                value = value.strip().rstrip('.')
                try:
                    stats[key.strip()] = int(value)
                except ValueError:
                    pass
        
        # Calculate used memory
        active = stats.get("Pages active", 0) * page_size
        wired = stats.get("Pages wired down", 0) * page_size
        compressed = stats.get("Pages occupied by compressor", 0) * page_size
        
        # Get total RAM
        total_ram = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
        
        used = active + wired + compressed
        pressure = (used / total_ram) * 100
        
        return round(pressure, 1)
        
    except Exception as e:
        logger.debug(f"Memory pressure read failed: {e}")
        return 50.0  # Safe default

def get_memory_pressure_level() -> str:
    """
    Uses the memory_pressure command for macOS native pressure level.
    """
    try:
        result = subprocess.run(
            ["memory_pressure"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        # Parse: "System-wide memory free percentage: 35%"
        for line in result.stdout.split('\n'):
            if "free percentage" in line.lower():
                pct = int(line.split(':')[-1].strip().rstrip('%'))
                if pct < 15:
                    return "Critical"
                elif pct < 30:
                    return "Warning"
                return "Normal"
                
        return "Normal"
        
    except Exception:
        return "Unknown"

# =============================================================================
# PROCESS MANAGEMENT
# =============================================================================

def find_pids_by_name(names: List[str]) -> List[int]:
    """Find all PIDs matching the given process names."""
    found = []
    
    try:
        result = subprocess.run(
            ["ps", "-ax", "-o", "pid,comm"],
            capture_output=True,
            text=True
        )
        
        for line in result.stdout.split('\n')[1:]:  # Skip header
            parts = line.split()
            if len(parts) >= 2:
                pid = int(parts[0])
                comm = parts[1]
                
                for name in names:
                    if name in comm:
                        found.append(pid)
                        break
                        
    except Exception as e:
        logger.debug(f"Process search failed: {e}")
    
    return found

def get_pid_listening_on_port(port: int) -> Optional[int]:
    """Find the PID of the process listening on the given port."""
    try:
        result = subprocess.run(
            ["lsof", "-i", f":{port}", "-t"],
            capture_output=True,
            text=True
        )
        
        if result.stdout.strip():
            return int(result.stdout.strip().split('\n')[0])
            
    except Exception:
        pass
    
    return None

def get_mlx_pid() -> Optional[int]:
    """Get the PID of the MLX/CodeBrain server."""
    # Try PID file first
    if Config.MLX_PID_FILE.exists():
        try:
            with open(Config.MLX_PID_FILE, "r") as f:
                pid = int(f.read().strip())
                # Verify still running
                if os.path.exists(f"/proc/{pid}") or _is_pid_running(pid):
                    return pid
        except Exception:
            pass
    
    # Fallback: Find by port
    return get_pid_listening_on_port(Config.CODEBRAIN_PORT)

def _is_pid_running(pid: int) -> bool:
    """Check if a PID is still running (macOS compatible)."""
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

# =============================================================================
# ACTUATORS
# =============================================================================

def set_qos(pids: List[int], mode: str):
    """
    Apply taskpolicy to control QoS class.
    
    mode: "background" = E-cores only (low power)
          "interactive" = All cores (full performance)
    """
    flag = "-b" if mode == "background" else "-B"
    
    for pid in pids:
        try:
            subprocess.run(
                ["taskpolicy", flag, "-p", str(pid)],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            logger.debug(f"Set QoS {mode} for PID {pid}")
            
        except Exception as e:
            logger.debug(f"taskpolicy failed for {pid}: {e}")

def renice_process(pid: int, niceness: int):
    """Adjust process priority via renice."""
    try:
        subprocess.run(
            ["renice", str(niceness), "-p", str(pid)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception:
        pass

def hibernate_mlx():
    """
    Signal the MLX wrapper to save state and exit.
    
    Sends SIGUSR1 which triggers:
    1. KV Cache serialization to disk
    2. Process termination
    3. RAM release (~6GB)
    """
    pid = get_mlx_pid()
    
    if pid is None:
        logger.debug("MLX not running, no hibernation needed")
        return False
    
    try:
        logger.warning(f"🔋 HIBERNATING MLX (PID {pid})")
        os.kill(pid, signal.SIGUSR1)
        
        # Cleanup PID file
        if Config.MLX_PID_FILE.exists():
            Config.MLX_PID_FILE.unlink()
        
        # Send notification
        send_notification(
            "Energy Circuit Breaker",
            "⚡ CodeBrain hibernated to preserve system stability. Resume when ready."
        )
        
        return True
        
    except ProcessLookupError:
        logger.debug("MLX process already gone")
        return False
    except Exception as e:
        logger.error(f"Failed to hibernate MLX: {e}")
        return False

def send_notification(title: str, message: str):
    """Send a macOS notification."""
    try:
        script = f'''
        display notification "{message}" with title "{title}"
        '''
        subprocess.run(
            ["osascript", "-e", script],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception:
        pass

# =============================================================================
# PERSISTENCE
# =============================================================================

def save_metrics(metrics: BreakerMetrics):
    """Save daemon metrics to disk."""
    try:
        with open(Config.STATE_FILE, 'w') as f:
            json.dump(metrics.to_dict(), f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save metrics: {e}")

def load_metrics() -> BreakerMetrics:
    """Load daemon metrics from disk."""
    try:
        if Config.STATE_FILE.exists():
            with open(Config.STATE_FILE, 'r') as f:
                return BreakerMetrics.from_dict(json.load(f))
    except Exception:
        pass
    return BreakerMetrics()

# =============================================================================
# MAIN CONTROL LOOP
# =============================================================================

class EnergyCircuitBreaker:
    """
    The Circuit Breaker Daemon with Zero Entropy Governance.
    
    States:
        NOMINAL  - Full performance, all systems go
        WARNING  - Throttling active, Xcode on E-cores
        DEGRADED - Zero Entropy: Warming shadow model for failover
        TRIPPED  - MLX hibernated, maximum relief
        FAILOVER - Zero Entropy: Running on backup model
    """
    
    def __init__(self, enable_governance: bool = False, simulate_pressure: float = None):
        self.current_state = BreakerState.NOMINAL
        self.metrics = load_metrics()
        self.metrics.session_start = datetime.now().isoformat()
        self.simulate_pressure = simulate_pressure
        
        # Zero Entropy Governance integration
        self.governance_enabled = enable_governance
        self.governor = None
        
        if enable_governance:
            try:
                from governance_logic import ZeroEntropyGovernor
                self.governor = ZeroEntropyGovernor()
                logger.info("🧠 Zero Entropy Governance ENABLED")
            except ImportError:
                logger.warning("⚠️  governance_logic.py not found, running without governance")
                self.governance_enabled = False
        
    def assess_state(self, thermal: str, memory: float) -> BreakerState:
        """Determine the appropriate breaker state."""
        
        # CRITICAL TRIP CONDITIONS
        if thermal in Config.THRESHOLD_THERMAL_TRIP:
            return BreakerState.TRIPPED
        if memory > Config.THRESHOLD_MEM_CRIT:
            return BreakerState.TRIPPED
        
        # WARNING CONDITIONS
        if thermal == "Fair":
            return BreakerState.WARNING
        if memory > Config.THRESHOLD_MEM_WARN:
            return BreakerState.WARNING
        
        # ALL CLEAR
        return BreakerState.NOMINAL
    
    def transition(self, new_state: BreakerState):
        """Handle state transitions."""
        
        if new_state == self.current_state:
            return
        
        old_state = self.current_state
        self.current_state = new_state
        
        logger.info(f"⚡ STATE TRANSITION: {old_state.value} → {new_state.value}")
        
        # Execute transition actions
        xcode_pids = find_pids_by_name(Config.PROC_XCODE)
        
        if new_state == BreakerState.NOMINAL:
            # Restore full performance
            set_qos(xcode_pids, "interactive")
            self.metrics.last_resume_time = datetime.now().isoformat()
            
        elif new_state == BreakerState.WARNING:
            # Throttle Xcode to E-cores
            set_qos(xcode_pids, "background")
            self.metrics.total_throttle_events += 1
            
        elif new_state == BreakerState.TRIPPED:
            # Full trip - hibernate MLX
            set_qos(xcode_pids, "background")
            hibernate_mlx()
            self.metrics.total_trips += 1
            self.metrics.last_trip_time = datetime.now().isoformat()
        
        save_metrics(self.metrics)
    
    def run(self):
        """Main daemon loop with Zero Entropy Governance integration."""
        
        logger.info("=" * 60)
        logger.info("⚡ ENERGY CIRCUIT BREAKER - ACTIVE")
        logger.info(f"   Memory Warning: {Config.THRESHOLD_MEM_WARN}%")
        logger.info(f"   Memory Critical: {Config.THRESHOLD_MEM_CRIT}%")
        logger.info(f"   Poll Interval: {Config.POLL_INTERVAL}s")
        if self.governance_enabled:
            logger.info("   🧠 Zero Entropy Governance: ENABLED")
        logger.info("=" * 60)
        
        # Handle simulation mode
        if self.simulate_pressure is not None:
            logger.warning(f"⚠️  SIMULATION MODE: Pressure = {self.simulate_pressure:.0%}")
            simulated_memory = self.simulate_pressure * 100
            target_state = self.assess_state("Nominal", simulated_memory)
            self.transition(target_state)
            logger.info(f"Simulation complete. State: {self.current_state.value}")
            return
        
        while True:
            try:
                # === SENSOR READ ===
                thermal = get_thermal_status()
                memory = get_memory_pressure()
                
                # === ZERO ENTROPY GOVERNANCE CHECK ===
                governance_action = None
                if self.governance_enabled and self.governor:
                    health = self.governor.get_model_health() if hasattr(self.governor, 'get_model_health') else {}
                    latency = health.get("latency", 0.05)
                    governance_action = self.governor.decide_action(latency)
                    
                    if governance_action == "TRIGGER_FAILOVER":
                        logger.warning("🧠 Governance: FAILOVER triggered")
                        self.governor.execute_failover()
                        self.current_state = BreakerState.FAILOVER
                    elif governance_action == "WARMUP_BACKUP":
                        logger.info("🧠 Governance: Warming shadow model")
                        self.governor.warm_shadow_model()
                        if self.current_state == BreakerState.NOMINAL:
                            self.current_state = BreakerState.DEGRADED
                    elif governance_action == "ATTEMPT_RECOVERY":
                        logger.info("🧠 Governance: Attempting recovery")
                        if self.governor.execute_recovery():
                            self.current_state = BreakerState.NOMINAL
                
                # === STANDARD STATE ASSESSMENT ===
                if self.current_state not in [BreakerState.FAILOVER, BreakerState.DEGRADED]:
                    target_state = self.assess_state(thermal, memory)
                    self.transition(target_state)
                
                # === PERIODIC LOGGING ===
                if self.current_state != BreakerState.NOMINAL:
                    gov_status = f" Gov={governance_action}" if governance_action else ""
                    logger.info(
                        f"[{self.current_state.value.upper()}] "
                        f"Thermal={thermal} Memory={memory}%{gov_status}"
                    )
                
                time.sleep(Config.POLL_INTERVAL)
                
            except KeyboardInterrupt:
                logger.info("Shutdown requested")
                break
            except Exception as e:
                logger.error(f"Loop error: {e}")
                time.sleep(Config.POLL_INTERVAL)
        
        logger.info("Circuit Breaker shut down cleanly")

# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Energy Circuit Breaker with Zero Entropy Governance"
    )
    parser.add_argument(
        "--simulate-pressure",
        type=float,
        metavar="0.0-1.0",
        help="Simulate memory pressure for testing (0.0-1.0)"
    )
    parser.add_argument(
        "--with-governance",
        action="store_true",
        help="Enable Zero Entropy Governance for predictive model failover"
    )
    parser.add_argument(
        "--governance-only",
        action="store_true",
        help="Run only the Zero Entropy Governor (no circuit breaker)"
    )
    
    args = parser.parse_args()
    
    Config.ensure_dirs()
    
    # Check for Zero Entropy Governance mode
    if args.governance_only:
        try:
            from governance_logic import ZeroEntropyGovernor
            governor = ZeroEntropyGovernor()
            governor.run(simulate_pressure=args.simulate_pressure)
            return
        except ImportError:
            print("❌ governance_logic.py not found. Run in standard mode.")
    
    # Run integrated or standalone breaker
    breaker = EnergyCircuitBreaker(
        enable_governance=args.with_governance,
        simulate_pressure=args.simulate_pressure
    )
    breaker.run()


if __name__ == "__main__":
    main()
