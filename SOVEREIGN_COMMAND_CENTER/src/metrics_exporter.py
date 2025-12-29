#!/usr/bin/env python3
"""
METRICS EXPORTER - Lord Protocol v2.0
Export metrics to Prometheus, JSON, and more
"""
import asyncio, json, logging, time, subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List

try:
    from aiohttp import web
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
DATA_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "data"
LOG_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("MetricsExporter")

class MetricsExporter:
    """Export system metrics in various formats."""
    
    def __init__(self, port: int = 9090):
        self.port = port
        self.app = web.Application() if AIOHTTP_AVAILABLE else None
        self.metrics_cache: Dict = {}
        self.last_update = 0
        
        if self.app:
            self.app.router.add_get('/metrics', self.prometheus_metrics)
            self.app.router.add_get('/metrics.json', self.json_metrics)
            self.app.router.add_get('/health', self.health)
    
    def collect_metrics(self) -> Dict:
        """Collect all metrics."""
        if time.time() - self.last_update < 5:
            return self.metrics_cache
        
        metrics = {
            'timestamp': datetime.now().isoformat(),
            'memory': self._get_memory(),
            'services': self._get_services(),
            'breaker': self._get_breaker(),
        }
        
        self.metrics_cache = metrics
        self.last_update = time.time()
        return metrics
    
    def _get_memory(self) -> Dict:
        try:
            r = subprocess.run(['vm_stat'], capture_output=True, text=True, timeout=5)
            stats = {}
            for line in r.stdout.split('\n')[1:]:
                if ':' in line:
                    k, v = line.split(':')
                    try: stats[k.strip()] = int(v.strip().rstrip('.'))
                    except: pass
            
            page_size = 16384
            active = stats.get('Pages active', 0) * page_size
            wired = stats.get('Pages wired down', 0) * page_size
            free = stats.get('Pages free', 0) * page_size
            
            return {
                'used_bytes': active + wired,
                'free_bytes': free,
                'used_percent': (active + wired) / (16 * 1024**3) * 100
            }
        except:
            return {}
    
    def _get_services(self) -> Dict[str, int]:
        services = {'guardian': 8080, 'ollama': 11434, 'redis': 6379, 'axiom': 8005}
        result = {}
        for name, port in services.items():
            try:
                r = subprocess.run(['lsof', '-i', f':{port}', '-t'], 
                                  capture_output=True, text=True, timeout=2)
                result[name] = 1 if r.stdout.strip() else 0
            except:
                result[name] = 0
        return result
    
    def _get_breaker(self) -> Dict:
        try:
            log = Path.home() / "STEM_SCAFFOLDING" / "logs" / "circuit_breaker.log"
            if log.exists():
                for line in reversed(log.read_text().split('\n')[-20:]):
                    if "STATE TRANSITION" in line:
                        state = line.split("→")[-1].strip()
                        return {'state': state, 'state_code': {'nominal': 0, 'warning': 1, 'tripped': 2}.get(state, 3)}
        except:
            pass
        return {'state': 'unknown', 'state_code': 3}
    
    def to_prometheus(self, metrics: Dict) -> str:
        """Convert metrics to Prometheus format."""
        lines = []
        
        # Memory
        if 'memory' in metrics:
            m = metrics['memory']
            lines.append(f"# HELP sovereign_memory_used_bytes Memory used in bytes")
            lines.append(f"# TYPE sovereign_memory_used_bytes gauge")
            lines.append(f"sovereign_memory_used_bytes {m.get('used_bytes', 0)}")
            
            lines.append(f"# HELP sovereign_memory_used_percent Memory used percentage")
            lines.append(f"# TYPE sovereign_memory_used_percent gauge")
            lines.append(f"sovereign_memory_used_percent {m.get('used_percent', 0):.2f}")
        
        # Services
        if 'services' in metrics:
            lines.append(f"# HELP sovereign_service_up Service health (1=up, 0=down)")
            lines.append(f"# TYPE sovereign_service_up gauge")
            for name, status in metrics['services'].items():
                lines.append(f'sovereign_service_up{{service="{name}"}} {status}')
        
        # Breaker
        if 'breaker' in metrics:
            lines.append(f"# HELP sovereign_breaker_state Circuit breaker state (0=nominal, 1=warning, 2=tripped)")
            lines.append(f"# TYPE sovereign_breaker_state gauge")
            lines.append(f"sovereign_breaker_state {metrics['breaker'].get('state_code', 3)}")
        
        return '\n'.join(lines)
    
    async def prometheus_metrics(self, request):
        """Prometheus metrics endpoint."""
        metrics = self.collect_metrics()
        return web.Response(text=self.to_prometheus(metrics), content_type='text/plain')
    
    async def json_metrics(self, request):
        """JSON metrics endpoint."""
        return web.json_response(self.collect_metrics())
    
    async def health(self, request):
        return web.json_response({'status': 'healthy'})
    
    async def start(self):
        if not self.app:
            logger.error("aiohttp not available")
            return
        
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', self.port)
        await site.start()
        logger.info(f"📊 Metrics Exporter running on http://0.0.0.0:{self.port}")
        
        while True:
            await asyncio.sleep(3600)
    
    def export_to_file(self, filepath: Path):
        """Export metrics to JSON file."""
        metrics = self.collect_metrics()
        with open(filepath, 'w') as f:
            json.dump(metrics, f, indent=2)
        logger.info(f"📁 Metrics exported to {filepath}")

if __name__ == "__main__":
    exporter = MetricsExporter(port=9090)
    # Quick export
    exporter.export_to_file(DATA_DIR / "metrics_snapshot.json")
    print(f"Prometheus format:\n{exporter.to_prometheus(exporter.collect_metrics())}")
    
    # Run server
    asyncio.run(exporter.start())
