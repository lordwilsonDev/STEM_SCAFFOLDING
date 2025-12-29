#!/usr/bin/env python3
"""
PERFORMANCE PROFILER - Lord Protocol v2.0
Live performance profiling for M4 Mac
"""
import asyncio, subprocess, json, logging, time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from collections import deque

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
DATA_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "data"
LOG_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "profiler.log"), logging.StreamHandler()])
logger = logging.getLogger("Profiler")

@dataclass
class PerformanceSample:
    timestamp: str
    memory_used_gb: float
    memory_pressure: str
    cpu_user: float
    cpu_system: float
    cpu_idle: float
    processes: int
    load_avg: List[float]
    thermal_state: str

class PerformanceProfiler:
    def __init__(self):
        self.samples: deque = deque(maxlen=1000)
        self.baselines: Dict[str, float] = {}
        self.alerts: List[Dict] = []
        
    def get_memory_stats(self) -> Dict:
        try:
            result = subprocess.run(['vm_stat'], capture_output=True, text=True, timeout=5)
            stats = {}
            for line in result.stdout.split('\n')[1:]:
                if ':' in line:
                    k, v = line.split(':')
                    try: stats[k.strip()] = int(v.strip().rstrip('.'))
                    except: pass
            
            page_size = 16384  # M4
            active = stats.get('Pages active', 0) * page_size
            wired = stats.get('Pages wired down', 0) * page_size
            compressed = stats.get('Pages occupied by compressor', 0) * page_size
            free = stats.get('Pages free', 0) * page_size
            
            total_gb = 16.0
            used_gb = (active + wired + compressed) / (1024**3)
            
            return {
                'used_gb': round(used_gb, 2),
                'free_gb': round(total_gb - used_gb, 2),
                'active_gb': round(active / (1024**3), 2),
                'wired_gb': round(wired / (1024**3), 2),
                'compressed_gb': round(compressed / (1024**3), 2)
            }
        except:
            return {'used_gb': 0, 'free_gb': 0}

    def get_cpu_stats(self) -> Dict:
        try:
            result = subprocess.run(['top', '-l', '1', '-n', '0'], capture_output=True, text=True, timeout=10)
            for line in result.stdout.split('\n'):
                if 'CPU usage' in line:
                    parts = line.split(':')[1].strip().split(',')
                    user = float(parts[0].split('%')[0].strip())
                    sys = float(parts[1].split('%')[0].strip())
                    idle = float(parts[2].split('%')[0].strip())
                    return {'user': user, 'system': sys, 'idle': idle}
        except:
            pass
        return {'user': 0, 'system': 0, 'idle': 100}

    def get_load_average(self) -> List[float]:
        try:
            result = subprocess.run(['sysctl', '-n', 'vm.loadavg'], capture_output=True, text=True, timeout=5)
            parts = result.stdout.strip().strip('{}').split()
            return [float(x) for x in parts[:3]]
        except:
            return [0.0, 0.0, 0.0]

    def get_process_count(self) -> int:
        try:
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True, timeout=5)
            return len(result.stdout.strip().split('\n')) - 1
        except:
            return 0

    def get_thermal_state(self) -> str:
        thermal_file = Path("/tmp/energy_breaker_thermal_signal")
        try:
            if thermal_file.exists():
                return thermal_file.read_text().strip()
        except:
            pass
        return "Nominal"

    def get_memory_pressure(self) -> str:
        try:
            result = subprocess.run(['memory_pressure'], capture_output=True, text=True, timeout=5)
            if 'normal' in result.stdout.lower(): return 'normal'
            if 'warn' in result.stdout.lower(): return 'warning'
            if 'critical' in result.stdout.lower(): return 'critical'
        except:
            pass
        return 'unknown'

    def sample(self) -> PerformanceSample:
        mem = self.get_memory_stats()
        cpu = self.get_cpu_stats()
        
        sample = PerformanceSample(
            timestamp=datetime.now().isoformat(),
            memory_used_gb=mem['used_gb'],
            memory_pressure=self.get_memory_pressure(),
            cpu_user=cpu['user'],
            cpu_system=cpu['system'],
            cpu_idle=cpu['idle'],
            processes=self.get_process_count(),
            load_avg=self.get_load_average(),
            thermal_state=self.get_thermal_state()
        )
        
        self.samples.append(sample)
        return sample

    def calculate_baseline(self):
        """Calculate performance baselines from recent samples."""
        if len(self.samples) < 10:
            return
        
        recent = list(self.samples)[-50:]
        self.baselines = {
            'memory_gb': sum(s.memory_used_gb for s in recent) / len(recent),
            'cpu_user': sum(s.cpu_user for s in recent) / len(recent),
            'cpu_system': sum(s.cpu_system for s in recent) / len(recent),
            'processes': sum(s.processes for s in recent) // len(recent)
        }
        logger.info(f"📏 Baseline: Mem={self.baselines['memory_gb']:.1f}GB, "
                   f"CPU={self.baselines['cpu_user']:.1f}%")

    def detect_anomalies(self, sample: PerformanceSample) -> List[Dict]:
        if not self.baselines:
            return []
        
        anomalies = []
        
        # Memory spike
        if sample.memory_used_gb > self.baselines.get('memory_gb', 8) * 1.3:
            anomalies.append({'type': 'memory_spike', 'value': sample.memory_used_gb,
                            'baseline': self.baselines.get('memory_gb', 0)})
        
        # CPU spike
        if sample.cpu_user > self.baselines.get('cpu_user', 20) * 2:
            anomalies.append({'type': 'cpu_spike', 'value': sample.cpu_user,
                            'baseline': self.baselines.get('cpu_user', 0)})
        
        return anomalies

    def get_summary(self) -> Dict:
        if not self.samples:
            return {}
        
        recent = list(self.samples)[-10:]
        return {
            'samples': len(self.samples),
            'avg_memory_gb': round(sum(s.memory_used_gb for s in recent) / len(recent), 2),
            'avg_cpu': round(sum(s.cpu_user for s in recent) / len(recent), 1),
            'thermal': recent[-1].thermal_state,
            'pressure': recent[-1].memory_pressure,
            'baselines': self.baselines
        }

    async def run(self, interval: float = 5.0):
        logger.info("📊 Performance Profiler started")
        
        while True:
            try:
                sample = self.sample()
                
                # Update baseline every 50 samples
                if len(self.samples) % 50 == 0:
                    self.calculate_baseline()
                
                # Check for anomalies
                anomalies = self.detect_anomalies(sample)
                for a in anomalies:
                    logger.warning(f"⚠️ Anomaly: {a['type']} = {a['value']}")
                    self.alerts.append({**a, 'timestamp': sample.timestamp})
                
                logger.debug(f"📊 Mem: {sample.memory_used_gb}GB | CPU: {sample.cpu_user}% | "
                            f"Thermal: {sample.thermal_state}")
                
            except Exception as e:
                logger.error(f"Profiler error: {e}")
            
            await asyncio.sleep(interval)

if __name__ == "__main__":
    profiler = PerformanceProfiler()
    sample = profiler.sample()
    print(f"Memory: {sample.memory_used_gb}GB")
    print(f"CPU: User={sample.cpu_user}%, System={sample.cpu_system}%, Idle={sample.cpu_idle}%")
    print(f"Thermal: {sample.thermal_state}")
    print(f"Pressure: {sample.memory_pressure}")
    asyncio.run(profiler.run())
