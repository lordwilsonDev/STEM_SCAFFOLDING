#!/usr/bin/env python3
"""
==============================================================================
TELEMETRY AGGREGATOR - Unified Metrics Collection
==============================================================================
Lord Protocol v2.0

Central hub for collecting, aggregating, and distributing system telemetry
from all Sovereign Stack components.

Features:
- Real-time metrics from all services
- Redis-backed persistence
- WebSocket streaming
- Historical data analysis
- Anomaly detection
==============================================================================
"""

import asyncio
import json
import logging
import os
import subprocess
import time
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from collections import deque
import threading

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

try:
    import aiohttp
    from aiohttp import web
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False

# =============================================================================
# CONFIGURATION
# =============================================================================

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING"
CONFIG_PATH = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "config" / "thresholds.yaml"
LOG_DIR = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / "telemetry.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("TelemetryAggregator")

# =============================================================================
# DATA MODELS
# =============================================================================

@dataclass
class SystemMetrics:
    timestamp: str
    memory_used_percent: float
    memory_free_mb: float
    cpu_percent: float
    thermal_state: str
    thermal_celsius: float = 0.0

@dataclass
class ServiceHealth:
    name: str
    port: int
    status: str  # healthy, degraded, down
    latency_ms: float
    last_check: str
    error: Optional[str] = None

@dataclass
class BreakerStatus:
    state: str  # nominal, warning, degraded, tripped
    memory_percent: float
    thermal_state: str
    last_transition: str
    hibernated_pids: List[int] = field(default_factory=list)

@dataclass
class ModelStatus:
    name: str
    loaded: bool
    size_gb: float
    last_used: Optional[str] = None

@dataclass
class TelemetrySnapshot:
    timestamp: str
    system: SystemMetrics
    services: List[ServiceHealth]
    breaker: BreakerStatus
    models: List[ModelStatus]
    uptime_seconds: float

# =============================================================================
# METRICS COLLECTORS
# =============================================================================

class MetricsCollector:
    """Base class for metrics collection."""
    
    def __init__(self):
        self.start_time = time.time()
    
    def get_uptime(self) -> float:
        return time.time() - self.start_time

    def get_memory_stats(self) -> Dict[str, float]:
        """Get memory statistics using vm_stat."""
        try:
            result = subprocess.run(
                ['vm_stat'], capture_output=True, text=True, timeout=5
            )
            lines = result.stdout.strip().split('\n')
            page_size = 16384  # Apple Silicon default
            
            stats = {}
            for line in lines[1:]:
                if ':' in line:
                    key, value = line.split(':')
                    value = value.strip().rstrip('.')
                    try:
                        stats[key.strip()] = int(value)
                    except ValueError:
                        pass
            
            # Calculate memory usage
            total_ram_bytes = 16 * 1024 * 1024 * 1024  # 16GB
            active = stats.get('Pages active', 0) * page_size
            wired = stats.get('Pages wired down', 0) * page_size
            compressed = stats.get('Pages occupied by compressor', 0) * page_size
            free = stats.get('Pages free', 0) * page_size
            
            used = active + wired + compressed
            used_percent = (used / total_ram_bytes) * 100
            free_mb = free / (1024 * 1024)
            
            return {
                'used_percent': round(used_percent, 1),
                'free_mb': round(free_mb, 1),
                'active_gb': round(active / (1024**3), 2),
                'wired_gb': round(wired / (1024**3), 2),
                'compressed_gb': round(compressed / (1024**3), 2)
            }
        except Exception as e:
            logger.error(f"Failed to get memory stats: {e}")
            return {'used_percent': 0.0, 'free_mb': 0.0}

    def get_cpu_usage(self) -> float:
        """Get CPU usage percentage."""
        try:
            result = subprocess.run(
                ['ps', '-A', '-o', '%cpu'],
                capture_output=True, text=True, timeout=5
            )
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            total = sum(float(line.strip()) for line in lines if line.strip())
            return min(round(total / 8, 1), 100.0)  # 8 cores
        except Exception as e:
            logger.error(f"Failed to get CPU usage: {e}")
            return 0.0

    def get_thermal_state(self) -> Dict[str, Any]:
        """Get thermal state from sensor file."""
        thermal_file = Path("/tmp/energy_breaker_thermal_signal")
        try:
            if thermal_file.exists():
                content = thermal_file.read_text().strip()
                return {'state': content, 'celsius': 0.0}
            return {'state': 'Nominal', 'celsius': 0.0}
        except Exception:
            return {'state': 'Unknown', 'celsius': 0.0}

    async def check_service_health(self, name: str, host: str, port: int) -> ServiceHealth:
        """Check if a service is healthy."""
        import socket
        start_time = time.time()
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((host, port))
            sock.close()
            
            latency = (time.time() - start_time) * 1000
            status = "healthy" if result == 0 else "down"
            
            return ServiceHealth(
                name=name,
                port=port,
                status=status,
                latency_ms=round(latency, 2),
                last_check=datetime.now().isoformat(),
                error=None if result == 0 else "Connection refused"
            )
        except Exception as e:
            return ServiceHealth(
                name=name,
                port=port,
                status="down",
                latency_ms=-1,
                last_check=datetime.now().isoformat(),
                error=str(e)
            )

    async def get_ollama_models(self) -> List[ModelStatus]:
        """Get loaded Ollama models."""
        try:
            proc = await asyncio.create_subprocess_exec(
                'curl', '-s', 'http://127.0.0.1:11434/api/tags',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=5)
            data = json.loads(stdout.decode())
            
            models = []
            for model in data.get('models', []):
                size_bytes = model.get('size', 0)
                models.append(ModelStatus(
                    name=model['name'],
                    loaded=True,
                    size_gb=round(size_bytes / (1024**3), 2),
                    last_used=model.get('modified_at')
                ))
            return models
        except Exception as e:
            logger.error(f"Failed to get Ollama models: {e}")
            return []

    def get_breaker_status(self) -> BreakerStatus:
        """Read circuit breaker status from log."""
        log_file = SOVEREIGN_ROOT / "logs" / "circuit_breaker.log"
        try:
            if log_file.exists():
                with open(log_file, 'r') as f:
                    lines = f.readlines()[-10:]
                
                state = "nominal"
                memory = 0.0
                thermal = "Nominal"
                last_transition = ""
                
                for line in reversed(lines):
                    if "STATE TRANSITION" in line:
                        parts = line.split("→")
                        if len(parts) >= 2:
                            state = parts[-1].strip()
                            last_transition = line.split('[')[0].strip()
                        break
                    elif "Memory=" in line:
                        import re
                        match = re.search(r'Memory=(\d+\.?\d*)%', line)
                        if match:
                            memory = float(match.group(1))
                        match = re.search(r'Thermal=(\w+)', line)
                        if match:
                            thermal = match.group(1)
                
                return BreakerStatus(
                    state=state,
                    memory_percent=memory,
                    thermal_state=thermal,
                    last_transition=last_transition
                )
        except Exception as e:
            logger.error(f"Failed to read breaker status: {e}")
        
        return BreakerStatus(
            state="unknown",
            memory_percent=0.0,
            thermal_state="Unknown",
            last_transition=""
        )

# =============================================================================
# TELEMETRY AGGREGATOR
# =============================================================================

class TelemetryAggregator:
    """Central telemetry aggregation service."""
    
    SERVICES = [
        ("guardian", "127.0.0.1", 8080),
        ("ollama", "127.0.0.1", 11434),
        ("redis", "127.0.0.1", 6379),
        ("axiom_bridge", "127.0.0.1", 8005),
        ("swarm_controller", "127.0.0.1", 5000),
        ("postgres", "127.0.0.1", 5432),
    ]
    
    def __init__(self):
        self.collector = MetricsCollector()
        self.history: deque = deque(maxlen=1000)
        self.subscribers: List[asyncio.Queue] = []
        self.running = False
        self.redis_client = None
        
        if REDIS_AVAILABLE:
            try:
                self.redis_client = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)
                self.redis_client.ping()
                logger.info("✅ Redis connection established")
            except Exception as e:
                logger.warning(f"Redis not available: {e}")
                self.redis_client = None

    async def collect_snapshot(self) -> TelemetrySnapshot:
        """Collect a complete telemetry snapshot."""
        mem_stats = self.collector.get_memory_stats()
        thermal = self.collector.get_thermal_state()
        
        system = SystemMetrics(
            timestamp=datetime.now().isoformat(),
            memory_used_percent=mem_stats['used_percent'],
            memory_free_mb=mem_stats['free_mb'],
            cpu_percent=self.collector.get_cpu_usage(),
            thermal_state=thermal['state'],
            thermal_celsius=thermal['celsius']
        )
        
        # Check all services
        service_checks = [
            self.collector.check_service_health(name, host, port)
            for name, host, port in self.SERVICES
        ]
        services = await asyncio.gather(*service_checks)
        
        # Get breaker and model status
        breaker = self.collector.get_breaker_status()
        models = await self.collector.get_ollama_models()
        
        snapshot = TelemetrySnapshot(
            timestamp=datetime.now().isoformat(),
            system=system,
            services=list(services),
            breaker=breaker,
            models=models,
            uptime_seconds=self.collector.get_uptime()
        )
        
        return snapshot

    def snapshot_to_dict(self, snapshot: TelemetrySnapshot) -> Dict:
        """Convert snapshot to dictionary."""
        return {
            'timestamp': snapshot.timestamp,
            'system': asdict(snapshot.system),
            'services': [asdict(s) for s in snapshot.services],
            'breaker': asdict(snapshot.breaker),
            'models': [asdict(m) for m in snapshot.models],
            'uptime_seconds': snapshot.uptime_seconds
        }

    async def publish_snapshot(self, snapshot: TelemetrySnapshot):
        """Publish snapshot to all subscribers and Redis."""
        data = self.snapshot_to_dict(snapshot)
        
        # Store in history
        self.history.append(data)
        
        # Publish to Redis
        if self.redis_client:
            try:
                self.redis_client.set(
                    "sovereign:telemetry:latest",
                    json.dumps(data),
                    ex=60  # 60 second expiry
                )
                self.redis_client.lpush(
                    "sovereign:telemetry:history",
                    json.dumps(data)
                )
                self.redis_client.ltrim("sovereign:telemetry:history", 0, 999)
            except Exception as e:
                logger.error(f"Redis publish error: {e}")
        
        # Notify WebSocket subscribers
        for queue in self.subscribers:
            try:
                queue.put_nowait(data)
            except asyncio.QueueFull:
                pass

    async def run(self, interval: float = 5.0):
        """Run the telemetry collection loop."""
        self.running = True
        logger.info(f"🚀 Telemetry Aggregator started (interval: {interval}s)")
        
        while self.running:
            try:
                snapshot = await self.collect_snapshot()
                await self.publish_snapshot(snapshot)
                
                # Log summary
                healthy = sum(1 for s in snapshot.services if s.status == "healthy")
                total = len(snapshot.services)
                logger.info(
                    f"📊 Mem: {snapshot.system.memory_used_percent}% | "
                    f"CPU: {snapshot.system.cpu_percent}% | "
                    f"Breaker: {snapshot.breaker.state} | "
                    f"Services: {healthy}/{total}"
                )
                
            except Exception as e:
                logger.error(f"Collection error: {e}")
            
            await asyncio.sleep(interval)

    def stop(self):
        """Stop the telemetry collection."""
        self.running = False
        logger.info("🛑 Telemetry Aggregator stopped")

    def subscribe(self) -> asyncio.Queue:
        """Subscribe to telemetry updates."""
        queue = asyncio.Queue(maxsize=100)
        self.subscribers.append(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue):
        """Unsubscribe from telemetry updates."""
        if queue in self.subscribers:
            self.subscribers.remove(queue)

    def get_history(self, count: int = 100) -> List[Dict]:
        """Get recent telemetry history."""
        return list(self.history)[-count:]

# =============================================================================
# API SERVER
# =============================================================================

class TelemetryServer:
    """HTTP/WebSocket server for telemetry data."""
    
    def __init__(self, aggregator: TelemetryAggregator, port: int = 8888):
        self.aggregator = aggregator
        self.port = port
        self.app = None
        
        if AIOHTTP_AVAILABLE:
            self.app = web.Application()
            self.setup_routes()

    def setup_routes(self):
        """Setup HTTP routes."""
        self.app.router.add_get('/', self.index)
        self.app.router.add_get('/api/telemetry', self.get_telemetry)
        self.app.router.add_get('/api/telemetry/history', self.get_history)
        self.app.router.add_get('/api/services', self.get_services)
        self.app.router.add_get('/api/health', self.health_check)
        self.app.router.add_get('/ws', self.websocket_handler)

    async def index(self, request):
        """Serve the dashboard."""
        dashboard_path = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "dashboard" / "index.html"
        if dashboard_path.exists():
            return web.FileResponse(dashboard_path)
        return web.Response(text="Sovereign Command Center - API Running", content_type="text/html")

    async def get_telemetry(self, request):
        """Get latest telemetry snapshot."""
        snapshot = await self.aggregator.collect_snapshot()
        return web.json_response(self.aggregator.snapshot_to_dict(snapshot))

    async def get_history(self, request):
        """Get telemetry history."""
        count = int(request.query.get('count', 100))
        history = self.aggregator.get_history(count)
        return web.json_response(history)

    async def get_services(self, request):
        """Get service health status."""
        snapshot = await self.aggregator.collect_snapshot()
        return web.json_response([asdict(s) for s in snapshot.services])

    async def health_check(self, request):
        """Health check endpoint."""
        return web.json_response({
            'status': 'healthy',
            'uptime': self.aggregator.collector.get_uptime(),
            'version': '2.0.0'
        })

    async def websocket_handler(self, request):
        """WebSocket handler for real-time updates."""
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        
        queue = self.aggregator.subscribe()
        logger.info("📡 WebSocket client connected")
        
        try:
            while True:
                data = await queue.get()
                await ws.send_json(data)
        except Exception as e:
            logger.info(f"WebSocket closed: {e}")
        finally:
            self.aggregator.unsubscribe(queue)
        
        return ws

    async def start(self):
        """Start the server."""
        if self.app:
            runner = web.AppRunner(self.app)
            await runner.setup()
            site = web.TCPSite(runner, '0.0.0.0', self.port)
            await site.start()
            logger.info(f"🌐 Telemetry server running on http://0.0.0.0:{self.port}")

# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

async def main():
    """Main entry point."""
    logger.info("=" * 60)
    logger.info("🔭 SOVEREIGN TELEMETRY AGGREGATOR")
    logger.info("=" * 60)
    
    aggregator = TelemetryAggregator()
    server = TelemetryServer(aggregator, port=8888)
    
    # Start server
    await server.start()
    
    # Run telemetry collection
    await aggregator.run(interval=5.0)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
