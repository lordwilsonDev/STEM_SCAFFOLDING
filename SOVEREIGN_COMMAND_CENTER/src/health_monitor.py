#!/usr/bin/env python3
"""
SOVEREIGN HEALTH MONITOR - Lord Protocol v2.0
Unified heartbeat system for all services
"""
import asyncio, json, logging, socket, time
from datetime import datetime
from pathlib import Path
from typing import Dict

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING"
LOG_DIR = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "health_monitor.log"), logging.StreamHandler()])
logger = logging.getLogger("HealthMonitor")

try:
    import redis
    REDIS = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)
except:
    REDIS = None

class HealthMonitor:
    SERVICES = {
        "guardian": {"host": "127.0.0.1", "port": 8080, "critical": True},
        "ollama": {"host": "127.0.0.1", "port": 11434, "critical": True},
        "redis": {"host": "127.0.0.1", "port": 6379, "critical": True},
        "axiom_bridge": {"host": "127.0.0.1", "port": 8005, "critical": False},
        "postgres": {"host": "127.0.0.1", "port": 5432, "critical": False},
        "telemetry": {"host": "127.0.0.1", "port": 8888, "critical": False},
        "homarr": {"host": "127.0.0.1", "port": 7575, "critical": False},
    }
    
    def __init__(self):
        self.health_states: Dict[str, Dict] = {}
        self.start_time = time.time()
        
    def check_port(self, host: str, port: int, timeout: float = 2.0) -> tuple:
        start = time.time()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            latency = (time.time() - start) * 1000
            return result == 0, latency
        except:
            return False, -1

    def collect_health(self) -> Dict:
        results = {"timestamp": datetime.now().isoformat(), "services": {}, "summary": {}}
        healthy = 0; critical_down = []
        
        for name, cfg in self.SERVICES.items():
            is_up, latency = self.check_port(cfg["host"], cfg["port"])
            status = "healthy" if is_up else "down"
            
            results["services"][name] = {
                "status": status, "port": cfg["port"], "latency_ms": round(latency, 2),
                "critical": cfg["critical"], "last_check": datetime.now().isoformat()
            }
            
            if is_up: healthy += 1
            elif cfg["critical"]: critical_down.append(name)
            
            self.health_states[name] = results["services"][name]
        
        results["summary"] = {
            "total": len(self.SERVICES), "healthy": healthy,
            "health_percent": round(healthy / len(self.SERVICES) * 100, 1),
            "critical_down": critical_down,
            "uptime_seconds": round(time.time() - self.start_time, 1)
        }
        
        return results

    def publish_health(self, health: Dict):
        if REDIS:
            try:
                REDIS.set("sovereign:health:latest", json.dumps(health), ex=30)
                REDIS.lpush("sovereign:health:history", json.dumps(health))
                REDIS.ltrim("sovereign:health:history", 0, 999)
            except: pass

    async def run(self, interval: float = 5.0):
        logger.info("💓 SOVEREIGN HEALTH MONITOR STARTED")
        
        while True:
            health = self.collect_health()
            self.publish_health(health)
            
            summary = health["summary"]
            status = "🟢" if not summary["critical_down"] else "🔴"
            logger.info(f"{status} Health: {summary['healthy']}/{summary['total']} | "
                       f"Critical Down: {summary['critical_down'] or 'None'}")
            
            await asyncio.sleep(interval)

if __name__ == "__main__":
    asyncio.run(HealthMonitor().run())
