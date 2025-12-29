#!/usr/bin/env python3
"""
RESOURCE OPTIMIZER - Lord Protocol v2.0
Intelligent resource management for M4 Mac
"""
import asyncio, subprocess, logging, json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple
from dataclasses import dataclass

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "optimizer.log"), logging.StreamHandler()])
logger = logging.getLogger("ResourceOptimizer")

@dataclass
class ProcessInfo:
    pid: int
    name: str
    cpu: float
    memory_mb: float
    is_sovereign: bool = False

class ResourceOptimizer:
    # Sovereign processes we protect
    SOVEREIGN_PROCESSES = [
        "ollama", "guardian", "python3", "redis", "circuit_breaker",
        "immune_system", "telemetry", "axiom_bridge"
    ]
    
    # Known resource hogs to deprioritize
    DEPRIORITIZE = ["Safari", "Chrome", "Firefox", "Electron", "Slack", "Discord"]
    
    def __init__(self):
        self.process_cache: Dict[int, ProcessInfo] = {}
        self.optimization_history: List[Dict] = []
    
    def get_processes(self) -> List[ProcessInfo]:
        """Get all running processes with resource usage."""
        try:
            result = subprocess.run(
                ['ps', '-axo', 'pid,pcpu,rss,comm'],
                capture_output=True, text=True, timeout=5
            )
            processes = []
            for line in result.stdout.strip().split('\n')[1:]:
                parts = line.split()
                if len(parts) >= 4:
                    pid = int(parts[0])
                    cpu = float(parts[1])
                    memory_mb = float(parts[2]) / 1024
                    name = parts[3].split('/')[-1]
                    
                    is_sovereign = any(s.lower() in name.lower() for s in self.SOVEREIGN_PROCESSES)
                    processes.append(ProcessInfo(pid, name, cpu, memory_mb, is_sovereign))
            
            return sorted(processes, key=lambda p: p.memory_mb, reverse=True)
        except Exception as e:
            logger.error(f"Failed to get processes: {e}")
            return []
    
    def get_memory_hogs(self, min_mb: float = 500) -> List[ProcessInfo]:
        """Get processes using more than min_mb memory."""
        return [p for p in self.get_processes() if p.memory_mb > min_mb and not p.is_sovereign]
    
    def get_cpu_hogs(self, min_cpu: float = 50) -> List[ProcessInfo]:
        """Get processes using more than min_cpu %."""
        return [p for p in self.get_processes() if p.cpu > min_cpu and not p.is_sovereign]
    
    def set_process_qos(self, pid: int, mode: str = "background"):
        """Set QoS class for a process."""
        try:
            subprocess.run(['taskpolicy', '-b', f'{pid}'], capture_output=True, timeout=5)
            logger.info(f"Set QoS {mode} for PID {pid}")
            return True
        except:
            return False
    
    def renice_process(self, pid: int, nice: int = 10):
        """Adjust process priority."""
        try:
            subprocess.run(['renice', str(nice), str(pid)], capture_output=True, timeout=5)
            logger.info(f"Reniced PID {pid} to {nice}")
            return True
        except:
            return False
    
    def recommend_optimizations(self) -> List[Dict]:
        """Generate optimization recommendations."""
        recommendations = []
        
        # Memory hogs
        for proc in self.get_memory_hogs(1000):
            recommendations.append({
                "type": "memory_hog",
                "process": proc.name,
                "pid": proc.pid,
                "usage_mb": round(proc.memory_mb, 1),
                "action": "deprioritize",
                "reason": f"{proc.name} using {proc.memory_mb:.0f}MB"
            })
        
        # CPU hogs
        for proc in self.get_cpu_hogs(80):
            recommendations.append({
                "type": "cpu_hog",
                "process": proc.name,
                "pid": proc.pid,
                "usage_cpu": round(proc.cpu, 1),
                "action": "throttle",
                "reason": f"{proc.name} using {proc.cpu:.0f}% CPU"
            })
        
        # Deprioritize known resource hogs
        for proc in self.get_processes():
            if any(d.lower() in proc.name.lower() for d in self.DEPRIORITIZE):
                if proc.memory_mb > 300 or proc.cpu > 20:
                    recommendations.append({
                        "type": "known_hog",
                        "process": proc.name,
                        "pid": proc.pid,
                        "action": "deprioritize",
                        "reason": f"Known resource-heavy app"
                    })
        
        return recommendations
    
    async def optimize(self, dry_run: bool = True) -> Dict:
        """Run optimization pass."""
        logger.info(f"🔧 Running optimization pass (dry_run={dry_run})")
        
        recommendations = self.recommend_optimizations()
        applied = []
        
        for rec in recommendations:
            if not dry_run:
                if rec["action"] == "deprioritize":
                    if self.renice_process(rec["pid"], 15):
                        applied.append(rec)
                elif rec["action"] == "throttle":
                    if self.set_process_qos(rec["pid"], "background"):
                        applied.append(rec)
        
        result = {
            "timestamp": datetime.now().isoformat(),
            "recommendations": len(recommendations),
            "applied": len(applied),
            "dry_run": dry_run,
            "details": recommendations[:10]  # Top 10
        }
        
        self.optimization_history.append(result)
        logger.info(f"✅ Optimization complete: {len(recommendations)} recommendations, {len(applied)} applied")
        
        return result
    
    def get_resource_summary(self) -> Dict:
        """Get current resource usage summary."""
        procs = self.get_processes()
        sovereign = [p for p in procs if p.is_sovereign]
        
        return {
            "total_processes": len(procs),
            "sovereign_processes": len(sovereign),
            "sovereign_memory_mb": round(sum(p.memory_mb for p in sovereign), 1),
            "sovereign_cpu": round(sum(p.cpu for p in sovereign), 1),
            "total_memory_mb": round(sum(p.memory_mb for p in procs), 1),
            "memory_hogs": len(self.get_memory_hogs(500)),
            "cpu_hogs": len(self.get_cpu_hogs(50)),
            "top_memory": [{"name": p.name, "mb": round(p.memory_mb, 1)} for p in procs[:5]],
            "top_cpu": [{"name": p.name, "cpu": round(p.cpu, 1)} for p in sorted(procs, key=lambda x: x.cpu, reverse=True)[:5]]
        }
    
    async def run(self, interval: float = 60.0, auto_optimize: bool = False):
        """Run optimizer loop."""
        logger.info("⚡ Resource Optimizer started")
        
        while True:
            try:
                summary = self.get_resource_summary()
                logger.info(f"📊 Summary: {summary['sovereign_processes']} sovereign procs, "
                           f"{summary['sovereign_memory_mb']:.0f}MB sovereign memory")
                
                if auto_optimize and (summary['memory_hogs'] > 0 or summary['cpu_hogs'] > 0):
                    await self.optimize(dry_run=False)
                    
            except Exception as e:
                logger.error(f"Optimizer error: {e}")
            
            await asyncio.sleep(interval)

if __name__ == "__main__":
    opt = ResourceOptimizer()
    print(json.dumps(opt.get_resource_summary(), indent=2))
    asyncio.run(opt.run(interval=30, auto_optimize=False))
