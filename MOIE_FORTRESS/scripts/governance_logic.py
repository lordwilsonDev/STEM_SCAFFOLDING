#!/usr/bin/env python3
"""
==============================================================================
ZERO ENTROPY GOVERNANCE - Predictive Inversion Logic
==============================================================================
Lord Protocol v2.0

The Zero Entropy Governor acts as a "Probabilistic Traffic Controller" for
the MLX model infrastructure. It doesn't wait for crashes - it ANTICIPATES
performance degradation and preemptively shifts to a more stable state.

Core Principles:
1. PREDICTIVE INVERSION - Switch before the user notices lag
2. SHADOW MODELS - Keep lightweight models warm for instant failover
3. LATENCY CONSCIOUSNESS - Sub-200ms response is the sacred boundary
4. ENTROPY MINIMIZATION - Reduce cognitive load on the system

State Machine:
    NOMINAL  - Primary model (7B) performing < 50ms/token
    DEGRADED - Latency > 150ms OR memory > 70%, start warming backup
    FAILOVER - Traffic routed to Sentinel model (1.5B)
    RECOVERY - Attempting to restore primary model

==============================================================================
"""

import subprocess
import time
import json
import logging
import requests
from pathlib import Path
from dataclasses import dataclass, asdict, field
from enum import Enum
from typing import Optional, Dict, List, Tuple
from datetime import datetime

# =============================================================================
# CONFIGURATION
# =============================================================================

class GovernanceConfig:
    """Zero Entropy Governance Configuration"""
    
    # === Models ===
    PRIMARY_MODEL = "mlx-community/Qwen2.5-Coder-7B-Instruct-4bit"
    FAILOVER_MODEL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
    SENTINEL_MODEL = "mlx-community/Qwen2.5-0.5B-Instruct-4bit"
    
    # === Thresholds ===
    ENTROPY_THRESHOLD_WARN = 0.70      # 70% memory = start warming backup
    ENTROPY_THRESHOLD_CRIT = 0.85      # 85% memory = trigger failover
    LATENCY_NOMINAL = 0.050            # 50ms/token - ideal
    LATENCY_DEGRADED = 0.150           # 150ms/token - concerning
    LATENCY_CRITICAL = 0.300           # 300ms/token - unacceptable
    
    # === Timing ===
    HEALTH_CHECK_INTERVAL = 5          # Seconds between health checks
    WARMUP_DELAY = 2                   # Seconds to warm up shadow model
    RECOVERY_COOLDOWN = 60             # Seconds before attempting recovery
    
    # === Endpoints ===
    PRIMARY_PORT = 8080
    BACKUP_PORT = 8081
    
    # === Paths ===
    STATE_FILE = Path.home() / ".cache" / "zero_entropy" / "governance_state.json"
    METRICS_FILE = Path.home() / ".cache" / "zero_entropy" / "entropy_metrics.json"
    
    @classmethod
    def ensure_dirs(cls):
        cls.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

# =============================================================================
# LOGGING
# =============================================================================

GovernanceConfig.ensure_dirs()

logger = logging.getLogger("ZeroEntropyGovernor")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    ))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# =============================================================================
# DATA TYPES
# =============================================================================

class GovernanceState(Enum):
    """Zero Entropy Governance States"""
    NOMINAL = "nominal"        # Primary model, optimal performance
    DEGRADED = "degraded"      # Primary model struggling, warming backup
    FAILOVER = "failover"      # Switched to lightweight model
    RECOVERY = "recovery"      # Attempting to restore primary


@dataclass
class EntropySnapshot:
    """A point-in-time entropy measurement"""
    timestamp: str
    memory_pressure: float
    thermal_pressure: str
    model_latency: float
    tokens_per_second: float
    kv_cache_size_mb: float
    active_model: str
    governance_state: str


@dataclass
class LatencyMetrics:
    """Latency tracking for predictive analysis"""
    last_10_samples: List[float] = field(default_factory=list)
    rolling_average: float = 0.0
    trend: str = "stable"  # rising, falling, stable
    last_update: str = ""
    
    def add_sample(self, latency: float):
        """Add a latency sample and recalculate metrics"""
        self.last_10_samples.append(latency)
        if len(self.last_10_samples) > 10:
            self.last_10_samples = self.last_10_samples[-10:]
        
        if len(self.last_10_samples) >= 2:
            old_avg = sum(self.last_10_samples[:-1]) / len(self.last_10_samples[:-1])
            new_avg = sum(self.last_10_samples) / len(self.last_10_samples)
            self.rolling_average = new_avg
            
            if new_avg > old_avg * 1.1:
                self.trend = "rising"
            elif new_avg < old_avg * 0.9:
                self.trend = "falling"
            else:
                self.trend = "stable"
        else:
            self.rolling_average = latency
            self.trend = "stable"
        
        self.last_update = datetime.now().isoformat()


@dataclass
class GovernanceMetrics:
    """Zero Entropy Governance Metrics"""
    total_failovers: int = 0
    total_recoveries: int = 0
    total_entropy_events: int = 0
    uptime_seconds: float = 0.0
    primary_uptime_percent: float = 100.0
    last_failover_time: Optional[str] = None
    last_recovery_time: Optional[str] = None
    latency: LatencyMetrics = field(default_factory=LatencyMetrics)
    
    def to_dict(self) -> Dict:
        d = asdict(self)
        return d
    
    @classmethod
    def from_dict(cls, d: Dict) -> 'GovernanceMetrics':
        if 'latency' in d and isinstance(d['latency'], dict):
            d['latency'] = LatencyMetrics(**d['latency'])
        return cls(**d) if d else cls()


# =============================================================================
# SENSOR FUNCTIONS
# =============================================================================

def get_system_entropy() -> float:
    """
    Calculate system entropy as memory pressure percentage.
    Uses vm_stat for accurate M-series memory metrics.
    """
    try:
        # Get page size (M1 uses 16KB pages)
        page_size = 16384
        
        result = subprocess.run(
            ["vm_stat"],
            capture_output=True,
            text=True
        )
        
        stats = {}
        for line in result.stdout.split('\n'):
            if ':' in line:
                key, value = line.split(':')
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
        import os
        total_ram = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES')
        
        used = active + wired + compressed
        entropy = used / total_ram
        
        return round(entropy, 3)
        
    except Exception as e:
        logger.debug(f"Entropy calculation failed: {e}")
        return 0.5  # Safe default


def get_model_health(port: int = GovernanceConfig.PRIMARY_PORT) -> Dict:
    """
    Query the MLX model server's health endpoint.
    Returns latency, KV cache size, and status.
    """
    try:
        start = time.time()
        response = requests.get(
            f"http://localhost:{port}/health",
            timeout=5
        )
        latency = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            return {
                "status": "healthy",
                "latency": latency,
                "kv_cache_mb": data.get("kv_cache_mb", 0),
                "tokens_per_second": data.get("tokens_per_second", 0),
                "model": data.get("model", "unknown"),
                "cache_full": data.get("cache_full", False)
            }
        else:
            return {"status": "unhealthy", "latency": latency}
            
    except requests.exceptions.Timeout:
        return {"status": "timeout", "latency": 5.0}
    except requests.exceptions.ConnectionError:
        return {"status": "offline", "latency": 0.0}
    except Exception as e:
        return {"status": "error", "error": str(e), "latency": 0.0}


def get_thermal_status() -> str:
    """Read thermal pressure from sensor file or sysctl."""
    try:
        # Try the sensor file first
        sensor_file = Path("/tmp/energy_breaker_thermal_signal")
        if sensor_file.exists():
            with open(sensor_file, "r") as f:
                lines = f.readlines()
                if lines:
                    last = lines[-1].strip()
                    if ": " in last:
                        return last.split(": ")[-1]
        
        # Fallback to sysctl thermal level
        result = subprocess.run(
            ["sysctl", "machdep.xcpm.cpu_thermal_level"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            level = int(result.stdout.split(":")[-1].strip())
            if level == 0:
                return "Nominal"
            elif level == 1:
                return "Fair"
            elif level == 2:
                return "Serious"
            else:
                return "Critical"
        
        return "Nominal"
        
    except Exception:
        return "Unknown"


# =============================================================================
# ZERO ENTROPY GOVERNOR
# =============================================================================

class ZeroEntropyGovernor:
    """
    The Zero Entropy Governor - Predictive Inversion Controller
    
    This class implements the core governance logic that predicts
    performance degradation and preemptively switches to stable states.
    """
    
    def __init__(self):
        self.current_state = GovernanceState.NOMINAL
        self.active_model = GovernanceConfig.PRIMARY_MODEL
        self.active_port = GovernanceConfig.PRIMARY_PORT
        self.metrics = self._load_metrics()
        self.shadow_model_ready = False
        self.last_state_change = datetime.now()
        
        logger.info("🧠 Zero Entropy Governor initialized")
    
    # =========================================================================
    # DECISION ENGINE
    # =========================================================================
    
    def evaluate_entropy(self) -> Tuple[GovernanceState, List[str]]:
        """
        Evaluate system entropy and determine optimal state.
        Returns (target_state, actions_to_take).
        """
        actions = []
        
        # Gather sensor data
        entropy = get_system_entropy()
        thermal = get_thermal_status()
        health = get_model_health(self.active_port)
        
        # Record latency
        if health.get("latency", 0) > 0:
            self.metrics.latency.add_sample(health["latency"])
        
        avg_latency = self.metrics.latency.rolling_average
        latency_trend = self.metrics.latency.trend
        
        logger.debug(
            f"Entropy={entropy:.1%} Latency={avg_latency:.3f}s "
            f"Trend={latency_trend} Thermal={thermal}"
        )
        
        # === CRITICAL CONDITIONS (Immediate Failover) ===
        if entropy > GovernanceConfig.ENTROPY_THRESHOLD_CRIT:
            actions.append("CRITICAL_ENTROPY_DETECTED")
            return GovernanceState.FAILOVER, actions
        
        if health.get("status") in ["timeout", "offline"]:
            actions.append("MODEL_UNRESPONSIVE")
            return GovernanceState.FAILOVER, actions
        
        if health.get("cache_full", False):
            actions.append("KV_CACHE_EXHAUSTED")
            return GovernanceState.FAILOVER, actions
        
        if avg_latency > GovernanceConfig.LATENCY_CRITICAL:
            actions.append("LATENCY_CRITICAL")
            return GovernanceState.FAILOVER, actions
        
        if thermal in ["Serious", "Critical"]:
            actions.append("THERMAL_EMERGENCY")
            return GovernanceState.FAILOVER, actions
        
        # === DEGRADED CONDITIONS (Prepare for failover) ===
        if entropy > GovernanceConfig.ENTROPY_THRESHOLD_WARN:
            actions.append("ENTROPY_WARNING")
            return GovernanceState.DEGRADED, actions
        
        if avg_latency > GovernanceConfig.LATENCY_DEGRADED:
            actions.append("LATENCY_DEGRADED")
            return GovernanceState.DEGRADED, actions
        
        if latency_trend == "rising" and avg_latency > GovernanceConfig.LATENCY_NOMINAL * 2:
            actions.append("LATENCY_TREND_RISING")
            return GovernanceState.DEGRADED, actions
        
        # === RECOVERY CONDITIONS ===
        if self.current_state == GovernanceState.FAILOVER:
            # Check if we can recover to primary
            time_in_failover = (datetime.now() - self.last_state_change).total_seconds()
            
            if time_in_failover > GovernanceConfig.RECOVERY_COOLDOWN:
                if entropy < GovernanceConfig.ENTROPY_THRESHOLD_WARN * 0.8:
                    actions.append("RECOVERY_POSSIBLE")
                    return GovernanceState.RECOVERY, actions
        
        # === NOMINAL CONDITIONS ===
        if self.current_state in [GovernanceState.DEGRADED, GovernanceState.RECOVERY]:
            if (entropy < GovernanceConfig.ENTROPY_THRESHOLD_WARN * 0.9 and
                avg_latency < GovernanceConfig.LATENCY_NOMINAL * 1.5):
                actions.append("SYSTEM_STABILIZED")
                return GovernanceState.NOMINAL, actions
        
        # Stay in current state
        return self.current_state, []
    
    def decide_action(self, current_latency: float) -> str:
        """
        Simple decision interface for external callers.
        Returns: "MAINTAIN", "WARMUP_BACKUP", "TRIGGER_FAILOVER", "ATTEMPT_RECOVERY"
        """
        self.metrics.latency.add_sample(current_latency)
        target_state, _ = self.evaluate_entropy()
        
        if target_state == GovernanceState.FAILOVER:
            return "TRIGGER_FAILOVER"
        elif target_state == GovernanceState.DEGRADED:
            return "WARMUP_BACKUP"
        elif target_state == GovernanceState.RECOVERY:
            return "ATTEMPT_RECOVERY"
        else:
            return "MAINTAIN"
    
    # =========================================================================
    # ACTUATORS
    # =========================================================================
    
    def warm_shadow_model(self):
        """
        Pre-load the shadow model to enable instant failover.
        This keeps the 1.5B model in a "warm standby" state.
        """
        if self.shadow_model_ready:
            return
        
        logger.info(f"🔥 Warming shadow model: {GovernanceConfig.FAILOVER_MODEL}")
        
        try:
            # Signal the MLX server wrapper to load shadow model
            # This is done via a special endpoint
            requests.post(
                f"http://localhost:{GovernanceConfig.PRIMARY_PORT}/preload",
                json={"model": GovernanceConfig.FAILOVER_MODEL},
                timeout=10
            )
            self.shadow_model_ready = True
            logger.info("🔥 Shadow model ready for instant failover")
            
        except Exception as e:
            logger.debug(f"Shadow model warmup failed: {e}")
    
    def execute_failover(self):
        """
        Execute failover from primary to shadow model.
        This swaps traffic to the lightweight model without dropping the port.
        """
        logger.warning(f"⚠️  EXECUTING FAILOVER: {self.active_model} → {GovernanceConfig.FAILOVER_MODEL}")
        
        try:
            # Tell the server to swap models
            response = requests.post(
                f"http://localhost:{self.active_port}/swap",
                json={"model": GovernanceConfig.FAILOVER_MODEL},
                timeout=30
            )
            
            if response.status_code == 200:
                self.active_model = GovernanceConfig.FAILOVER_MODEL
                self.metrics.total_failovers += 1
                self.metrics.last_failover_time = datetime.now().isoformat()
                self.shadow_model_ready = False
                self._save_metrics()
                
                logger.info(f"✅ Failover complete. Now running: {self.active_model}")
                self._send_notification(
                    "Zero Entropy Governor",
                    f"Failover to {GovernanceConfig.FAILOVER_MODEL} complete"
                )
                return True
            else:
                logger.error(f"Failover request failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Failover execution failed: {e}")
            return False
    
    def execute_recovery(self):
        """
        Attempt to recover to the primary model.
        """
        logger.info(f"🔄 ATTEMPTING RECOVERY: {self.active_model} → {GovernanceConfig.PRIMARY_MODEL}")
        
        try:
            response = requests.post(
                f"http://localhost:{self.active_port}/swap",
                json={"model": GovernanceConfig.PRIMARY_MODEL},
                timeout=60
            )
            
            if response.status_code == 200:
                self.active_model = GovernanceConfig.PRIMARY_MODEL
                self.metrics.total_recoveries += 1
                self.metrics.last_recovery_time = datetime.now().isoformat()
                self._save_metrics()
                
                logger.info(f"✅ Recovery complete. Primary model restored.")
                self._send_notification(
                    "Zero Entropy Governor",
                    f"Recovered to {GovernanceConfig.PRIMARY_MODEL}"
                )
                return True
            else:
                logger.warning(f"Recovery request failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Recovery execution failed: {e}")
            return False
    
    # =========================================================================
    # STATE MACHINE
    # =========================================================================
    
    def transition(self, new_state: GovernanceState, actions: List[str]):
        """Handle state transitions with appropriate actions."""
        
        if new_state == self.current_state:
            # Same state, but may need to take action
            if new_state == GovernanceState.DEGRADED and not self.shadow_model_ready:
                self.warm_shadow_model()
            return
        
        old_state = self.current_state
        self.current_state = new_state
        self.last_state_change = datetime.now()
        
        logger.info(f"⚡ GOVERNANCE TRANSITION: {old_state.value} → {new_state.value}")
        logger.info(f"   Actions: {actions}")
        
        # Execute transition actions
        if new_state == GovernanceState.DEGRADED:
            self.warm_shadow_model()
            self.metrics.total_entropy_events += 1
            
        elif new_state == GovernanceState.FAILOVER:
            self.execute_failover()
            
        elif new_state == GovernanceState.RECOVERY:
            if self.execute_recovery():
                # If recovery succeeded, go straight to NOMINAL
                self.current_state = GovernanceState.NOMINAL
                self.last_state_change = datetime.now()
            else:
                # Recovery failed, stay in failover
                self.current_state = GovernanceState.FAILOVER
                
        elif new_state == GovernanceState.NOMINAL:
            logger.info("✅ System nominal. Entropy minimized.")
        
        self._save_metrics()
    
    # =========================================================================
    # MAIN LOOP
    # =========================================================================
    
    def run(self, simulate_pressure: float = None):
        """
        Main governance loop.
        
        Args:
            simulate_pressure: If set, simulates this memory pressure level
        """
        logger.info("=" * 60)
        logger.info("🧠 ZERO ENTROPY GOVERNOR - ACTIVE")
        logger.info(f"   Primary Model: {GovernanceConfig.PRIMARY_MODEL}")
        logger.info(f"   Failover Model: {GovernanceConfig.FAILOVER_MODEL}")
        logger.info(f"   Entropy Threshold: {GovernanceConfig.ENTROPY_THRESHOLD_CRIT:.0%}")
        logger.info(f"   Latency Limit: {GovernanceConfig.LATENCY_CRITICAL*1000:.0f}ms")
        logger.info("=" * 60)
        
        if simulate_pressure is not None:
            logger.warning(f"⚠️  SIMULATION MODE: Pressure = {simulate_pressure:.0%}")
            # Force a failover test
            self.metrics.latency.add_sample(0.5)  # Simulate high latency
            target_state, actions = GovernanceState.FAILOVER, ["SIMULATED_PRESSURE"]
            self.transition(target_state, actions)
            logger.info("Simulation complete.")
            return
        
        start_time = time.time()
        
        while True:
            try:
                # Evaluate current entropy
                target_state, actions = self.evaluate_entropy()
                
                # Execute transition if needed
                self.transition(target_state, actions)
                
                # Update uptime
                self.metrics.uptime_seconds = time.time() - start_time
                
                # Periodic logging
                if self.current_state != GovernanceState.NOMINAL:
                    entropy = get_system_entropy()
                    logger.info(
                        f"[{self.current_state.value.upper()}] "
                        f"Entropy={entropy:.1%} "
                        f"Latency={self.metrics.latency.rolling_average*1000:.0f}ms"
                    )
                
                time.sleep(GovernanceConfig.HEALTH_CHECK_INTERVAL)
                
            except KeyboardInterrupt:
                logger.info("Shutdown requested")
                break
            except Exception as e:
                logger.error(f"Governance loop error: {e}")
                time.sleep(GovernanceConfig.HEALTH_CHECK_INTERVAL)
        
        logger.info("Zero Entropy Governor shut down cleanly")
    
    # =========================================================================
    # PERSISTENCE
    # =========================================================================
    
    def _save_metrics(self):
        """Save governance metrics to disk."""
        try:
            with open(GovernanceConfig.METRICS_FILE, 'w') as f:
                json.dump(self.metrics.to_dict(), f, indent=2)
        except Exception as e:
            logger.debug(f"Failed to save metrics: {e}")
    
    def _load_metrics(self) -> GovernanceMetrics:
        """Load governance metrics from disk."""
        try:
            if GovernanceConfig.METRICS_FILE.exists():
                with open(GovernanceConfig.METRICS_FILE, 'r') as f:
                    return GovernanceMetrics.from_dict(json.load(f))
        except Exception:
            pass
        return GovernanceMetrics()
    
    def _send_notification(self, title: str, message: str):
        """Send a macOS notification."""
        try:
            script = f'display notification "{message}" with title "{title}"'
            subprocess.run(
                ["osascript", "-e", script],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        except Exception:
            pass
    
    # =========================================================================
    # PUBLIC API
    # =========================================================================
    
    def get_snapshot(self) -> EntropySnapshot:
        """Get current entropy snapshot for external monitoring."""
        entropy = get_system_entropy()
        thermal = get_thermal_status()
        health = get_model_health(self.active_port)
        
        return EntropySnapshot(
            timestamp=datetime.now().isoformat(),
            memory_pressure=entropy,
            thermal_pressure=thermal,
            model_latency=self.metrics.latency.rolling_average,
            tokens_per_second=health.get("tokens_per_second", 0),
            kv_cache_size_mb=health.get("kv_cache_mb", 0),
            active_model=self.active_model,
            governance_state=self.current_state.value
        )


# =============================================================================
# ENTRY POINT
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Zero Entropy Governor")
    parser.add_argument(
        "--simulate-pressure",
        type=float,
        help="Simulate memory pressure for testing (0.0-1.0)"
    )
    
    args = parser.parse_args()
    
    governor = ZeroEntropyGovernor()
    governor.run(simulate_pressure=args.simulate_pressure)


if __name__ == "__main__":
    main()
