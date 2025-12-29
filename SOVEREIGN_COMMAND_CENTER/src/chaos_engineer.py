#!/usr/bin/env python3
"""
CHAOS ENGINEER - Lord Protocol v2.0
Controlled chaos testing for resilience validation
"""
import asyncio, random, logging, subprocess, signal
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "chaos.log"), logging.StreamHandler()])
logger = logging.getLogger("ChaosEngineer")

@dataclass
class ChaosExperiment:
    name: str
    type: str  # memory_spike, cpu_spike, service_kill, network_delay
    duration_sec: float
    intensity: float  # 0.0 - 1.0
    target: Optional[str] = None

class ChaosEngineer:
    """Controlled chaos testing for system resilience."""
    
    SAFE_TARGETS = ["axiom_bridge", "telemetry"]  # Safe to kill
    NEVER_TARGET = ["ollama", "redis", "guardian"]  # Never kill
    
    def __init__(self):
        self.experiments: List[Dict] = []
        self.running_chaos = False
        
    async def memory_spike(self, size_mb: int, duration_sec: float):
        """Create temporary memory pressure."""
        logger.warning(f"🔥 CHAOS: Memory spike {size_mb}MB for {duration_sec}s")
        
        # Allocate memory
        data = bytearray(size_mb * 1024 * 1024)
        await asyncio.sleep(duration_sec)
        del data
        
        logger.info("✅ CHAOS: Memory spike complete")
        return {'type': 'memory_spike', 'size_mb': size_mb, 'duration': duration_sec}
    
    async def cpu_spike(self, cores: int, duration_sec: float):
        """Create CPU load."""
        logger.warning(f"🔥 CHAOS: CPU spike on {cores} cores for {duration_sec}s")
        
        async def spin(duration):
            end = asyncio.get_event_loop().time() + duration
            while asyncio.get_event_loop().time() < end:
                _ = sum(i*i for i in range(10000))
                await asyncio.sleep(0)
        
        tasks = [asyncio.create_task(spin(duration_sec)) for _ in range(cores)]
        await asyncio.gather(*tasks)
        
        logger.info("✅ CHAOS: CPU spike complete")
        return {'type': 'cpu_spike', 'cores': cores, 'duration': duration_sec}
    
    async def service_restart(self, service: str, port: int):
        """Simulate service restart."""
        if service in self.NEVER_TARGET:
            logger.error(f"❌ Cannot target protected service: {service}")
            return None
        
        logger.warning(f"🔥 CHAOS: Simulating {service} restart")
        
        # Find and signal the process
        try:
            result = subprocess.run(['lsof', '-i', f':{port}', '-t'], 
                                   capture_output=True, text=True, timeout=5)
            if result.stdout.strip():
                pid = int(result.stdout.strip().split('\n')[0])
                # Send SIGHUP instead of SIGKILL for graceful restart
                subprocess.run(['kill', '-HUP', str(pid)], timeout=5)
                logger.info(f"✅ CHAOS: Sent SIGHUP to {service} (PID: {pid})")
        except Exception as e:
            logger.error(f"Service restart failed: {e}")
        
        return {'type': 'service_restart', 'service': service}
    
    async def network_delay(self, delay_ms: int, duration_sec: float):
        """Simulate network delay (requires sudo)."""
        logger.warning(f"🔥 CHAOS: Network delay {delay_ms}ms for {duration_sec}s")
        # This would require pfctl or dummynet on macOS - skipping for safety
        logger.info("⏭️ Network delay chaos requires elevated privileges - skipped")
        return {'type': 'network_delay', 'delay_ms': delay_ms, 'skipped': True}
    
    async def run_experiment(self, exp: ChaosExperiment) -> Dict:
        """Run a chaos experiment."""
        logger.info(f"🧪 Starting chaos experiment: {exp.name}")
        
        self.running_chaos = True
        result = {'experiment': exp.name, 'type': exp.type, 'started': datetime.now().isoformat()}
        
        try:
            if exp.type == 'memory_spike':
                size_mb = int(1000 * exp.intensity)  # Up to 1GB
                r = await self.memory_spike(size_mb, exp.duration_sec)
                result.update(r)
                
            elif exp.type == 'cpu_spike':
                cores = max(1, int(8 * exp.intensity))
                r = await self.cpu_spike(cores, exp.duration_sec)
                result.update(r)
                
            elif exp.type == 'service_restart':
                if exp.target in self.SAFE_TARGETS:
                    ports = {'axiom_bridge': 8005, 'telemetry': 8888}
                    r = await self.service_restart(exp.target, ports.get(exp.target, 0))
                    if r: result.update(r)
                else:
                    result['error'] = f"Cannot target {exp.target}"
                    
            elif exp.type == 'network_delay':
                r = await self.network_delay(int(100 * exp.intensity), exp.duration_sec)
                result.update(r)
                
            result['success'] = True
            
        except Exception as e:
            result['success'] = False
            result['error'] = str(e)
            logger.error(f"Chaos experiment failed: {e}")
        
        result['ended'] = datetime.now().isoformat()
        self.experiments.append(result)
        self.running_chaos = False
        
        return result
    
    async def random_chaos(self, duration_sec: float = 10.0, intensity: float = 0.3):
        """Run random chaos experiment."""
        exp_type = random.choice(['memory_spike', 'cpu_spike'])
        exp = ChaosExperiment(
            name=f"random_{exp_type}",
            type=exp_type,
            duration_sec=duration_sec,
            intensity=intensity
        )
        return await self.run_experiment(exp)
    
    def get_results(self) -> List[Dict]:
        return self.experiments

# Demo
if __name__ == "__main__":
    async def demo():
        chaos = ChaosEngineer()
        
        # Light memory spike
        exp = ChaosExperiment(
            name="light_memory_test",
            type="memory_spike",
            duration_sec=5.0,
            intensity=0.2
        )
        result = await chaos.run_experiment(exp)
        print(f"Result: {result}")
    
    print("⚠️  This is a chaos engineering tool. Use carefully!")
    print("Running light demo...")
    asyncio.run(demo())
