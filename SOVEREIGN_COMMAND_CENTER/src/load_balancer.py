#!/usr/bin/env python3
"""
DYNAMIC LOAD BALANCER - Lord Protocol v2.0
Adaptive load balancing for Ollama requests
"""
import asyncio, json, logging, time, random
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from collections import deque
from dataclasses import dataclass

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING"
LOG_DIR = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "load_balancer.log"), logging.StreamHandler()])
logger = logging.getLogger("LoadBalancer")

@dataclass
class OllamaInstance:
    host: str
    port: int
    weight: int = 100
    max_concurrent: int = 4
    active_requests: int = 0
    total_requests: int = 0
    total_latency: float = 0.0
    failures: int = 0
    last_health_check: float = 0.0
    healthy: bool = True

class LoadBalancer:
    def __init__(self):
        # Currently single instance, but ready for multi-instance
        self.instances = [
            OllamaInstance("127.0.0.1", 11434, weight=100, max_concurrent=4)
        ]
        self.request_history: deque = deque(maxlen=1000)
        self.strategy = "adaptive"  # round_robin, least_connections, adaptive
        self.rr_index = 0
        
    def get_healthy_instances(self) -> List[OllamaInstance]:
        return [i for i in self.instances if i.healthy]

    def select_instance(self) -> Optional[OllamaInstance]:
        healthy = self.get_healthy_instances()
        if not healthy: return None
        
        if self.strategy == "round_robin":
            self.rr_index = (self.rr_index + 1) % len(healthy)
            return healthy[self.rr_index]
            
        elif self.strategy == "least_connections":
            return min(healthy, key=lambda i: i.active_requests)
            
        elif self.strategy == "adaptive":
            # Score based on active connections, latency, and weight
            def score(inst):
                avg_latency = (inst.total_latency / max(inst.total_requests, 1))
                load_factor = inst.active_requests / inst.max_concurrent
                return inst.weight * (1 - load_factor) / max(avg_latency, 1)
            return max(healthy, key=score)
        
        return random.choice(healthy)

    async def health_check(self, instance: OllamaInstance) -> bool:
        import socket
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((instance.host, instance.port))
            sock.close()
            return result == 0
        except:
            return False

    async def check_all_instances(self):
        for inst in self.instances:
            was_healthy = inst.healthy
            inst.healthy = await self.health_check(inst)
            inst.last_health_check = time.time()
            
            if was_healthy and not inst.healthy:
                logger.warning(f"⚠️ Instance {inst.host}:{inst.port} went DOWN")
            elif not was_healthy and inst.healthy:
                logger.info(f"✅ Instance {inst.host}:{inst.port} is UP")

    async def proxy_request(self, model: str, prompt: str) -> Dict:
        instance = self.select_instance()
        if not instance:
            return {"error": "No healthy instances available"}
        
        instance.active_requests += 1
        start = time.time()
        
        try:
            proc = await asyncio.create_subprocess_exec(
                'curl', '-s', '-X', 'POST', f'http://{instance.host}:{instance.port}/api/generate',
                '-d', json.dumps({"model": model, "prompt": prompt, "stream": False}),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=120)
            
            latency = time.time() - start
            instance.total_requests += 1
            instance.total_latency += latency
            
            result = json.loads(stdout.decode())
            result["_lb_instance"] = f"{instance.host}:{instance.port}"
            result["_lb_latency_ms"] = round(latency * 1000, 2)
            
            self.request_history.append({
                "timestamp": datetime.now().isoformat(),
                "model": model, "instance": f"{instance.host}:{instance.port}",
                "latency_ms": result["_lb_latency_ms"], "success": True
            })
            
            return result
            
        except Exception as e:
            instance.failures += 1
            if instance.failures > 3:
                instance.healthy = False
                logger.warning(f"⚠️ Instance {instance.host}:{instance.port} marked unhealthy")
            return {"error": str(e)}
            
        finally:
            instance.active_requests -= 1

    def get_stats(self) -> Dict:
        return {
            "strategy": self.strategy,
            "instances": [{
                "host": i.host, "port": i.port, "healthy": i.healthy,
                "active_requests": i.active_requests, "total_requests": i.total_requests,
                "avg_latency_ms": round((i.total_latency / max(i.total_requests, 1)) * 1000, 2),
                "failures": i.failures
            } for i in self.instances],
            "recent_requests": len(self.request_history)
        }

    async def run(self, check_interval: float = 10.0):
        logger.info("⚖️ DYNAMIC LOAD BALANCER STARTED")
        while True:
            await self.check_all_instances()
            stats = self.get_stats()
            healthy = sum(1 for i in self.instances if i.healthy)
            logger.info(f"🔄 Instances: {healthy}/{len(self.instances)} healthy | "
                       f"Total requests: {sum(i.total_requests for i in self.instances)}")
            await asyncio.sleep(check_interval)

if __name__ == "__main__":
    asyncio.run(LoadBalancer().run())
