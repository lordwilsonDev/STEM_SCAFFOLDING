#!/usr/bin/env python3
"""
SOVEREIGN COMMAND CENTER - Unified Orchestrator
Lord Protocol v2.0

Master process that coordinates all Command Center components.
"""
import asyncio, logging, signal, sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from telemetry_aggregator import TelemetryAggregator, TelemetryServer
from auto_recovery import RecoveryEngine
from health_monitor import HealthMonitor
from model_hotswap import ModelHotSwap
from load_balancer import LoadBalancer

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(name)s] %(levelname)s: %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / "orchestrator.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("Orchestrator")

class SovereignOrchestrator:
    """Master orchestrator for all Command Center components."""
    
    def __init__(self):
        self.running = False
        self.tasks = []
        
        # Initialize components
        self.telemetry = TelemetryAggregator()
        self.server = TelemetryServer(self.telemetry, port=8888)
        self.recovery = RecoveryEngine()
        self.health = HealthMonitor()
        self.hotswap = ModelHotSwap()
        self.balancer = LoadBalancer()
    
    async def start(self):
        """Start all components."""
        logger.info("=" * 60)
        logger.info("🏰 SOVEREIGN COMMAND CENTER ORCHESTRATOR")
        logger.info("=" * 60)
        
        self.running = True
        
        # Start telemetry server
        await self.server.start()
        
        # Create tasks for each component
        self.tasks = [
            asyncio.create_task(self.telemetry.run(interval=5.0)),
            asyncio.create_task(self.recovery.run()),
            asyncio.create_task(self.health.run(interval=5.0)),
            asyncio.create_task(self.hotswap.run(interval=15.0)),
            asyncio.create_task(self.balancer.run(check_interval=10.0)),
        ]
        
        logger.info("✅ All components started")
        logger.info("📊 Dashboard: http://localhost:8888")
        
        # Wait for shutdown
        try:
            await asyncio.gather(*self.tasks)
        except asyncio.CancelledError:
            pass
    
    async def stop(self):
        """Stop all components."""
        logger.info("🛑 Shutting down...")
        self.running = False
        
        for task in self.tasks:
            task.cancel()
        
        await asyncio.gather(*self.tasks, return_exceptions=True)
        logger.info("✅ Shutdown complete")

async def main():
    orchestrator = SovereignOrchestrator()
    
    # Handle signals
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(orchestrator.stop()))
    
    await orchestrator.start()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
