#!/usr/bin/env python3
"""
AUTO-RECOVERY DAEMON - Lord Protocol v2.0
Monitors and recovers hibernated/crashed services with backoff
"""
import asyncio, json, logging, subprocess, time, yaml
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from collections import deque

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING"
CONFIG_PATH = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "config" / "thresholds.yaml"
LOG_DIR = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "logs"
STATE_FILE = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "data" / "recovery_state.json"
LOG_DIR.mkdir(parents=True, exist_ok=True)
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "auto_recovery.log"), logging.StreamHandler()])
logger = logging.getLogger("AutoRecovery")

@dataclass
class ServiceConfig:
    name: str; port: int; critical: bool; restart_command: str

@dataclass
class ServiceState:
    name: str; status: str; last_seen: str; recovery_attempts: int = 0
    backoff_until: Optional[str] = None

class RecoveryEngine:
    SERVICES = [
        ServiceConfig("guardian", 8080, True, "cd ~/STEM_SCAFFOLDING/guardian-service && python3 src/main.py"),
        ServiceConfig("ollama", 11434, True, "ollama serve"),
        ServiceConfig("axiom_bridge", 8005, False, "cd ~/STEM_SCAFFOLDING && python3 axiom_bridge_http.py"),
    ]
    
    def __init__(self):
        self.states: Dict[str, ServiceState] = {}
        self.history: deque = deque(maxlen=100)
        self.safe_memory = 60.0
        self.max_attempts = 3
        self.backoff_mult = 2.0
        self.base_delay = 60
        
    def get_memory(self) -> float:
        try:
            r = subprocess.run(['vm_stat'], capture_output=True, text=True, timeout=5)
            stats = {}
            for line in r.stdout.split('\n')[1:]:
                if ':' in line:
                    k, v = line.split(':'); stats[k.strip()] = int(v.strip().rstrip('.') or 0)
            used = (stats.get('Pages active',0) + stats.get('Pages wired down',0)) * 16384
            return (used / (16 * 1024**3)) * 100
        except: return 100.0

    def get_breaker_state(self) -> str:
        try:
            log = SOVEREIGN_ROOT / "logs" / "circuit_breaker.log"
            if log.exists():
                for line in reversed(log.read_text().split('\n')[-20:]):
                    if "STATE TRANSITION" in line: return line.split("→")[-1].strip()
        except: pass
        return "unknown"

    def is_safe(self) -> tuple:
        mem = self.get_memory()
        if mem > self.safe_memory: return False, f"Memory: {mem:.1f}%"
        breaker = self.get_breaker_state()
        if breaker in ["tripped", "failover"]: return False, f"Breaker: {breaker}"
        return True, "Safe"

    def is_running(self, port: int) -> bool:
        try:
            r = subprocess.run(['lsof', '-i', f':{port}', '-t'], capture_output=True, text=True, timeout=5)
            return bool(r.stdout.strip())
        except: return False

    async def recover(self, svc: ServiceConfig) -> bool:
        state = self.states.get(svc.name, ServiceState(svc.name, "unknown", datetime.now().isoformat()))
        
        if state.backoff_until:
            if datetime.now() < datetime.fromisoformat(state.backoff_until):
                return False
        
        if self.is_running(svc.port):
            state.status = "running"; state.recovery_attempts = 0
            self.states[svc.name] = state
            return True
            
        if state.recovery_attempts >= self.max_attempts:
            logger.warning(f"❌ {svc.name} max attempts exceeded")
            return False
            
        safe, reason = self.is_safe()
        if not safe:
            logger.info(f"⚠️ Unsafe: {reason}")
            return False
        
        state.recovery_attempts += 1
        logger.info(f"🔄 Recovering {svc.name} (attempt {state.recovery_attempts})")
        
        try:
            await asyncio.create_subprocess_shell(svc.restart_command,
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL, start_new_session=True)
            await asyncio.sleep(3)
            
            if self.is_running(svc.port):
                logger.info(f"✅ {svc.name} recovered!")
                state.status = "running"; state.recovery_attempts = 0; state.backoff_until = None
                self.states[svc.name] = state
                return True
        except Exception as e:
            logger.error(f"❌ {svc.name} failed: {e}")
        
        delay = min(self.base_delay * (self.backoff_mult ** state.recovery_attempts), 300)
        state.backoff_until = (datetime.now() + timedelta(seconds=delay)).isoformat()
        state.status = "failed"
        self.states[svc.name] = state
        return False

    async def run(self):
        logger.info("🔧 AUTO-RECOVERY DAEMON STARTED")
        while True:
            for svc in self.SERVICES:
                if not self.is_running(svc.port):
                    await self.recover(svc)
            await asyncio.sleep(30)

if __name__ == "__main__":
    asyncio.run(RecoveryEngine().run())
