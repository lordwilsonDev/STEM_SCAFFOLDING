#!/usr/bin/env python3
"""
API GATEWAY - Lord Protocol v2.0
Unified API gateway for all Sovereign services
"""
import asyncio, json, logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

try:
    from aiohttp import web, ClientSession
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "gateway.log"), logging.StreamHandler()])
logger = logging.getLogger("APIGateway")

class APIGateway:
    """Unified API gateway for all Sovereign services."""
    
    ROUTES = {
        # Route pattern -> (upstream_host, upstream_port)
        '/api/guardian': ('127.0.0.1', 8080),
        '/api/ollama': ('127.0.0.1', 11434),
        '/api/axiom': ('127.0.0.1', 8005),
        '/api/telemetry': ('127.0.0.1', 8888),
    }
    
    def __init__(self, port: int = 9000):
        self.port = port
        self.app = web.Application() if AIOHTTP_AVAILABLE else None
        self.session = None
        self.request_count = 0
        self.error_count = 0
        
        if self.app:
            self.setup_routes()
    
    def setup_routes(self):
        self.app.router.add_get('/health', self.health)
        self.app.router.add_get('/stats', self.stats)
        self.app.router.add_route('*', '/{path:.*}', self.proxy)
    
    async def health(self, request):
        return web.json_response({
            'status': 'healthy',
            'gateway': 'sovereign',
            'version': '2.0.0',
            'timestamp': datetime.now().isoformat()
        })
    
    async def stats(self, request):
        return web.json_response({
            'requests': self.request_count,
            'errors': self.error_count,
            'uptime': 'running',
            'routes': list(self.ROUTES.keys())
        })
    
    async def proxy(self, request):
        """Proxy request to upstream service."""
        self.request_count += 1
        path = '/' + request.match_info.get('path', '')
        
        # Find upstream
        upstream = None
        for route, target in self.ROUTES.items():
            if path.startswith(route):
                upstream = target
                # Rewrite path
                path = path[len(route):] or '/'
                break
        
        if not upstream:
            return web.json_response({'error': 'No upstream for route'}, status=404)
        
        host, port = upstream
        url = f'http://{host}:{port}{path}'
        
        try:
            if not self.session:
                self.session = ClientSession()
            
            async with self.session.request(
                request.method, url,
                headers={k: v for k, v in request.headers.items() if k.lower() not in ['host']},
                data=await request.read() if request.body_exists else None
            ) as resp:
                body = await resp.read()
                return web.Response(
                    body=body,
                    status=resp.status,
                    content_type=resp.content_type
                )
        except Exception as e:
            self.error_count += 1
            logger.error(f"Proxy error: {e}")
            return web.json_response({'error': str(e)}, status=502)
    
    async def start(self):
        if not self.app:
            logger.error("aiohttp not available")
            return
        
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, '0.0.0.0', self.port)
        await site.start()
        logger.info(f"🚀 API Gateway running on http://0.0.0.0:{self.port}")
        
        # Keep running
        while True:
            await asyncio.sleep(3600)
    
    async def cleanup(self):
        if self.session:
            await self.session.close()

if __name__ == "__main__":
    gateway = APIGateway(port=9000)
    try:
        asyncio.run(gateway.start())
    except KeyboardInterrupt:
        asyncio.run(gateway.cleanup())
