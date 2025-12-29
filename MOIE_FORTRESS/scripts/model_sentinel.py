#!/usr/bin/env python3
"""
==============================================================================
MODEL SENTINEL - Intelligent Process Manager for MLX Stack
==============================================================================
Lord Protocol v2.0 - Sovereign Manifold (Level 7)

The Sentinel is NOT a simple process manager.
It is an intelligent orchestrator that:

1. SPAWNS models on-demand (lazy loading)
2. KILLS models after idle timeout (aggressive memory reclamation)
3. SWAPS models based on task (Guardian ↔ CodeBrain)
4. SERIALIZES KV cache before kill (instant resumption)
5. MONITORS thermal pressure (preemptive throttling)
6. SHIELDS BROADCASTS with Temporal Jitter (side-channel protection)

This solves:
- Zombie Resources (100% memory reclaim via process kill)
- OOM crashes (never load two models simultaneously)
- Context Switching (KV cache preserved on disk)
- Thermal Throttling (preemptive E-core demotion)
- Timing Attacks (jittered broadcasts decorrelate activity)

==============================================================================
"""

import os
import sys
import time
import json
import signal
import socket
import logging
import subprocess
import threading
import random
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Callable, Any
from enum import Enum
from datetime import datetime

# =============================================================================
# PRIVATE CONTEXT PATH (RAM-VAULT)
# =============================================================================

PRIVATE_CONTEXT_PATH = Path.home() / "STEM_SCAFFOLDING" / "PRIVATE_CONTEXT"

# =============================================================================
# NOETIC SENTINEL - Temporal Jitter Shield
# =============================================================================

class NoeticSentinel:
    """
    The Noetic Sentinel protects broadcasts from side-channel timing attacks.
    
    By injecting randomized jitter, we decorrelate the actual compute time
    from the observable broadcast time, preventing adversaries from inferring
    private intent based on WHEN signals are sent.
    
    Principle: "The swarm sees the genius at random intervals; 
               the timing reveals nothing."
    """
    
    def __init__(self, 
                 min_jitter_ms: float = 50.0,
                 max_jitter_ms: float = 150.0,
                 log_to_ram_vault: bool = True):
        """
        Initialize the Noetic Sentinel.
        
        Args:
            min_jitter_ms: Minimum jitter in milliseconds
            max_jitter_ms: Maximum jitter in milliseconds
            log_to_ram_vault: Log broadcasts to volatile RAM-Vault only
        """
        self.min_jitter = min_jitter_ms / 1000.0  # Convert to seconds
        self.max_jitter = max_jitter_ms / 1000.0
        self.log_to_ram_vault = log_to_ram_vault
        self.broadcast_count = 0
        self.total_jitter_applied = 0.0
    
    def shield_broadcast(self, axiom_payload: Any) -> Any:
        """
        Shield a broadcast with Temporal Jitter.
        
        Injects randomized delay to break temporal correlation between
        compute time and broadcast time.
        
        Args:
            axiom_payload: The axiom to broadcast
            
        Returns:
            The same axiom (after jitter delay)
        """
        # Calculate fake 'heavy' work to mask real compute spikes
        jitter_buffer = random.uniform(self.min_jitter, self.max_jitter)
        
        # Track metrics
        self.broadcast_count += 1
        self.total_jitter_applied += jitter_buffer
        
        # Log to RAM-Vault only (volatile, never persisted)
        if self.log_to_ram_vault:
            self._log_to_vault(
                f"Verified Axiom #{self.broadcast_count} generated with "
                f"+{jitter_buffer*1000:.2f}ms jitter"
            )
        
        # Apply the jitter delay
        time.sleep(jitter_buffer)
        
        return axiom_payload
    
    def get_jitter_stats(self) -> Dict:
        """Get jitter statistics."""
        avg_jitter = (
            self.total_jitter_applied / self.broadcast_count 
            if self.broadcast_count > 0 else 0
        )
        return {
            "broadcast_count": self.broadcast_count,
            "total_jitter_seconds": round(self.total_jitter_applied, 3),
            "average_jitter_ms": round(avg_jitter * 1000, 2)
        }
    
    def _log_to_vault(self, message: str):
        """Log message to RAM-Vault (volatile storage only)."""
        try:
            log_dir = PRIVATE_CONTEXT_PATH / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)
            
            log_file = log_dir / "somatic.log"
            timestamp = datetime.now().isoformat()
            
            with open(log_file, "a") as f:
                f.write(f"[{timestamp}] {message}\n")
                
        except Exception:
            # Fail silently - vault may not be mounted
            pass


# =============================================================================
# CONFIGURATION
# =============================================================================

class ModelType(Enum):
    CODEBRAIN = "codebrain"     # Main 8B reasoning model
    GUARDIAN = "guardian"        # 1B safety model
    EMBEDDING = "embedding"      # Embedding model for RAG

@dataclass
class ModelConfig:
    name: str
    model_path: str
    port: int
    memory_mb: int             # Expected memory footprint
    timeout_seconds: int       # Idle timeout before kill
    priority: int              # Higher = more important
    requires_gpu: bool = True
    
MODELS: Dict[ModelType, ModelConfig] = {
    ModelType.CODEBRAIN: ModelConfig(
        name="CodeBrain",
        model_path="mlx-community/Qwen2.5-Coder-7B-Instruct-4bit",
        port=8080,
        memory_mb=5500,
        timeout_seconds=120,    # 2 minutes idle
        priority=10
    ),
    ModelType.GUARDIAN: ModelConfig(
        name="Guardian",
        model_path="mlx-community/Llama-Guard-3-1B-4bit",
        port=8081,
        memory_mb=800,
        timeout_seconds=30,     # Quick timeout - safety is fast
        priority=5
    ),
    ModelType.EMBEDDING: ModelConfig(
        name="Embedding",
        model_path="mlx-community/bge-small-en-v1.5",
        port=8082,
        memory_mb=400,
        timeout_seconds=300,    # 5 minutes - used often
        priority=3
    )
}

@dataclass
class SentinelConfig:
    cache_dir: Path = Path.home() / ".cache" / "moie_sentinel"
    pid_dir: Path = Path("/tmp")
    log_file: Path = Path.home() / ".cache" / "moie_sentinel" / "sentinel.log"
    max_memory_mb: int = 7000   # Never exceed this for models
    thermal_check_interval: int = 5
    health_check_interval: int = 10
    
config = SentinelConfig()
config.cache_dir.mkdir(parents=True, exist_ok=True)

# =============================================================================
# LOGGING
# =============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [SENTINEL] %(message)s',
    handlers=[
        logging.FileHandler(config.log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("Sentinel")

# =============================================================================
# MODEL PROCESS STATE
# =============================================================================

@dataclass
class ModelState:
    model_type: ModelType
    process: Optional[subprocess.Popen] = None
    pid: Optional[int] = None
    last_interaction: float = field(default_factory=time.time)
    is_throttled: bool = False
    memory_usage_mb: int = 0
    request_count: int = 0
    
    @property
    def is_alive(self) -> bool:
        if self.process is None:
            return False
        return self.process.poll() is None
    
    @property
    def idle_seconds(self) -> float:
        return time.time() - self.last_interaction

# =============================================================================
# THE SENTINEL
# =============================================================================

class ModelSentinel:
    """
    The Sentinel manages the lifecycle of all ML models.
    
    Key Principle: SERIAL EXECUTION
    - Only ONE model can be fully loaded at a time
    - Small utility models (embedding) may coexist with main model
    - Guardian and CodeBrain NEVER run simultaneously
    """
    
    def __init__(self):
        self.models: Dict[ModelType, ModelState] = {}
        self.current_primary: Optional[ModelType] = None
        self._lock = threading.RLock()
        self._running = True
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)
        
    def _shutdown(self, signum, frame):
        """Graceful shutdown - serialize all caches."""
        logger.info("Sentinel shutdown initiated...")
        self._running = False
        
        for model_type in list(self.models.keys()):
            self.hibernate(model_type)
        
        logger.info("Sentinel shutdown complete")
        sys.exit(0)
    
    # =========================================================================
    # LIFECYCLE MANAGEMENT
    # =========================================================================
    
    def wake(self, model_type: ModelType) -> bool:
        """
        Wake a model - load it into memory.
        
        If this is a primary model (CodeBrain/Guardian), ensure
        the other primary is hibernated first.
        """
        with self._lock:
            model_config = MODELS[model_type]
            
            # Check if already alive
            if model_type in self.models and self.models[model_type].is_alive:
                self.models[model_type].last_interaction = time.time()
                logger.debug(f"{model_config.name} already awake")
                return True
            
            # If waking a primary model, hibernate the other
            if model_type in [ModelType.CODEBRAIN, ModelType.GUARDIAN]:
                other = ModelType.GUARDIAN if model_type == ModelType.CODEBRAIN else ModelType.CODEBRAIN
                if other in self.models and self.models[other].is_alive:
                    logger.info(f"Serial Execution: Hibernating {MODELS[other].name} before waking {model_config.name}")
                    self.hibernate(other)
            
            # Check memory budget
            current_usage = self._get_total_memory_usage()
            if current_usage + model_config.memory_mb > config.max_memory_mb:
                logger.warning(f"Memory budget exceeded. Current: {current_usage}MB, Needed: {model_config.memory_mb}MB")
                self._free_memory(model_config.memory_mb)
            
            # Spawn the model
            return self._spawn(model_type)
    
    def _spawn(self, model_type: ModelType) -> bool:
        """Spawn a model process."""
        model_config = MODELS[model_type]
        
        logger.info(f"🔥 Igniting {model_config.name} on port {model_config.port}...")
        
        try:
            # Build command
            cmd = [
                sys.executable,  # Current Python interpreter
                str(Path(__file__).parent / "mlx_model_server.py"),
                "--model", model_config.model_path,
                "--port", str(model_config.port),
                "--cache-dir", str(config.cache_dir / model_type.value)
            ]
            
            # Spawn as new process group for clean killing
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                preexec_fn=os.setsid  # New session
            )
            
            # Wait for health check
            if not self._wait_for_ready(model_config.port):
                logger.error(f"Failed to start {model_config.name}")
                process.kill()
                return False
            
            # Record state
            state = ModelState(
                model_type=model_type,
                process=process,
                pid=process.pid,
                last_interaction=time.time(),
                memory_usage_mb=model_config.memory_mb
            )
            self.models[model_type] = state
            
            # Write PID file
            pid_file = config.pid_dir / f"moie_{model_type.value}.pid"
            pid_file.write_text(str(process.pid))
            
            if model_type in [ModelType.CODEBRAIN, ModelType.GUARDIAN]:
                self.current_primary = model_type
            
            logger.info(f"✅ {model_config.name} ready (PID: {process.pid})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to spawn {model_config.name}: {e}")
            return False
    
    def hibernate(self, model_type: ModelType) -> bool:
        """
        Hibernate a model - serialize state and kill process.
        
        This is the ONLY way to guarantee 100% memory reclamation.
        """
        with self._lock:
            if model_type not in self.models:
                return True
            
            state = self.models[model_type]
            model_config = MODELS[model_type]
            
            if not state.is_alive:
                del self.models[model_type]
                return True
            
            logger.info(f"❄️  Hibernating {model_config.name}...")
            
            try:
                # Send SIGUSR1 to trigger state serialization
                os.kill(state.pid, signal.SIGUSR1)
                
                # Wait briefly for serialization
                time.sleep(0.5)
                
                # Kill the process group
                os.killpg(os.getpgid(state.pid), signal.SIGTERM)
                
                # Wait for termination
                state.process.wait(timeout=5)
                
            except subprocess.TimeoutExpired:
                logger.warning(f"Force killing {model_config.name}")
                os.killpg(os.getpgid(state.pid), signal.SIGKILL)
                
            except ProcessLookupError:
                pass  # Already dead
            
            # Cleanup
            pid_file = config.pid_dir / f"moie_{model_type.value}.pid"
            if pid_file.exists():
                pid_file.unlink()
            
            del self.models[model_type]
            
            if self.current_primary == model_type:
                self.current_primary = None
            
            logger.info(f"❄️  {model_config.name} hibernated")
            return True
    
    def touch(self, model_type: ModelType):
        """Update last interaction time (keep-alive)."""
        if model_type in self.models:
            self.models[model_type].last_interaction = time.time()
    
    # =========================================================================
    # THERMAL & MEMORY MANAGEMENT
    # =========================================================================
    
    def _get_thermal_level(self) -> int:
        """Get current thermal pressure (0-3)."""
        try:
            result = subprocess.run(
                ["sysctl", "-n", "machdep.xcpm.cpu_thermal_level"],
                capture_output=True, text=True
            )
            return int(result.stdout.strip())
        except:
            return 0
    
    def _get_total_memory_usage(self) -> int:
        """Get total memory used by managed models."""
        return sum(
            state.memory_usage_mb 
            for state in self.models.values() 
            if state.is_alive
        )
    
    def _free_memory(self, needed_mb: int):
        """Free up memory by hibernating lowest-priority models."""
        # Sort by priority (lowest first)
        active = [
            (mt, self.models[mt]) 
            for mt in self.models 
            if self.models[mt].is_alive
        ]
        active.sort(key=lambda x: MODELS[x[0]].priority)
        
        freed = 0
        for model_type, state in active:
            if freed >= needed_mb:
                break
            
            self.hibernate(model_type)
            freed += state.memory_usage_mb
    
    def _apply_throttle(self, model_type: ModelType, throttle: bool):
        """Apply/remove CPU throttling via taskpolicy."""
        if model_type not in self.models:
            return
        
        state = self.models[model_type]
        if not state.is_alive or state.is_throttled == throttle:
            return
        
        pid = state.pid
        
        try:
            if throttle:
                # Move to E-cores, throttle disk
                subprocess.run(["taskpolicy", "-b", "-p", str(pid)], check=False)
                subprocess.run(["taskpolicy", "-d", "throttle", "-p", str(pid)], check=False)
                logger.info(f"⚡ Throttled {MODELS[model_type].name}")
            else:
                # Restore to normal
                subprocess.run(["taskpolicy", "-B", "-p", str(pid)], check=False)
                subprocess.run(["taskpolicy", "-d", "default", "-p", str(pid)], check=False)
                logger.debug(f"⚡ Unthrottled {MODELS[model_type].name}")
            
            state.is_throttled = throttle
            
        except Exception as e:
            logger.debug(f"Throttle failed: {e}")
    
    def _is_xcode_building(self) -> bool:
        """Check if Xcode is actively building."""
        try:
            result = subprocess.run(
                ["pgrep", "-x", "xcodebuild"],
                capture_output=True
            )
            return result.returncode == 0
        except:
            return False
    
    # =========================================================================
    # HEALTH & MONITORING
    # =========================================================================
    
    def _wait_for_ready(self, port: int, timeout: int = 30) -> bool:
        """Wait for a model to become healthy."""
        start = time.time()
        
        while time.time() - start < timeout:
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(1)
                    s.connect(("127.0.0.1", port))
                    return True
            except:
                time.sleep(0.5)
        
        return False
    
    def _check_idle_timeouts(self):
        """Hibernate models that have been idle too long."""
        for model_type in list(self.models.keys()):
            state = self.models.get(model_type)
            if not state or not state.is_alive:
                continue
            
            timeout = MODELS[model_type].timeout_seconds
            if state.idle_seconds > timeout:
                logger.info(f"⏰ {MODELS[model_type].name} idle for {int(state.idle_seconds)}s - hibernating")
                self.hibernate(model_type)
    
    def _monitor_loop(self):
        """Background monitoring loop."""
        while self._running:
            try:
                # Check thermal pressure
                thermal = self._get_thermal_level()
                is_building = self._is_xcode_building()
                
                # Throttle if thermal > 1 or Xcode is building
                should_throttle = thermal > 1 or is_building
                
                for model_type in self.models:
                    self._apply_throttle(model_type, should_throttle)
                
                # Check idle timeouts
                self._check_idle_timeouts()
                
                time.sleep(config.thermal_check_interval)
                
            except Exception as e:
                logger.error(f"Monitor error: {e}")
                time.sleep(config.thermal_check_interval)
    
    # =========================================================================
    # API
    # =========================================================================
    
    def get_status(self) -> Dict:
        """Get current status of all models."""
        return {
            model_type.value: {
                "alive": state.is_alive,
                "pid": state.pid,
                "idle_seconds": int(state.idle_seconds),
                "throttled": state.is_throttled,
                "memory_mb": state.memory_usage_mb,
                "requests": state.request_count
            }
            for model_type, state in self.models.items()
        }
    
    def run(self):
        """Start the Sentinel."""
        logger.info("=" * 60)
        logger.info("🛡️  MODEL SENTINEL - ACTIVE")
        logger.info(f"   Max Memory: {config.max_memory_mb}MB")
        logger.info(f"   Cache Dir: {config.cache_dir}")
        logger.info("=" * 60)
        
        # Start monitor thread
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()
        
        # Main loop - just keep alive
        try:
            while self._running:
                time.sleep(1)
        except KeyboardInterrupt:
            self._shutdown(None, None)

# =============================================================================
# CLI INTERFACE
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="MoIE Model Sentinel")
    parser.add_argument("command", choices=["run", "wake", "hibernate", "status"])
    parser.add_argument("--model", choices=["codebrain", "guardian", "embedding"])
    args = parser.parse_args()
    
    sentinel = ModelSentinel()
    
    if args.command == "run":
        sentinel.run()
        
    elif args.command == "wake":
        model_type = ModelType(args.model)
        sentinel.wake(model_type)
        
    elif args.command == "hibernate":
        model_type = ModelType(args.model)
        sentinel.hibernate(model_type)
        
    elif args.command == "status":
        print(json.dumps(sentinel.get_status(), indent=2))

if __name__ == "__main__":
    main()
