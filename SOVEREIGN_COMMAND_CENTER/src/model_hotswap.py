#!/usr/bin/env python3
"""
MODEL HOT-SWAP INTELLIGENCE - Lord Protocol v2.0
Dynamically swaps Ollama models based on memory pressure
"""
import asyncio, json, logging, subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING"
LOG_DIR = SOVEREIGN_ROOT / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "model_hotswap.log"), logging.StreamHandler()])
logger = logging.getLogger("ModelHotSwap")

class ModelHotSwap:
    # Model tiers by memory footprint
    LIGHTWEIGHT = ["llama3.2:1b", "vjepa-guardian:latest"]  # ~1-2GB
    STANDARD = ["phi3:latest"]  # ~2-4GB
    HEAVY = ["llama3:latest"]  # ~5GB+
    
    # Thresholds
    LOW_PRESSURE = 50.0
    HIGH_PRESSURE = 75.0
    CRITICAL_PRESSURE = 85.0
    
    def __init__(self):
        self.current_tier = "standard"
        self.loaded_models: List[str] = []
        self.ollama_url = "http://127.0.0.1:11434"
        
    def get_memory_percent(self) -> float:
        try:
            r = subprocess.run(['vm_stat'], capture_output=True, text=True, timeout=5)
            stats = {}
            for line in r.stdout.split('\n')[1:]:
                if ':' in line:
                    k, v = line.split(':')
                    try: stats[k.strip()] = int(v.strip().rstrip('.'))
                    except: pass
            used = (stats.get('Pages active',0) + stats.get('Pages wired down',0) + 
                   stats.get('Pages occupied by compressor',0)) * 16384
            return (used / (16 * 1024**3)) * 100
        except:
            return 100.0

    async def get_loaded_models(self) -> List[Dict]:
        try:
            proc = await asyncio.create_subprocess_exec(
                'curl', '-s', f'{self.ollama_url}/api/tags',
                stdout=asyncio.subprocess.PIPE)
            stdout, _ = await proc.communicate()
            data = json.loads(stdout.decode())
            return data.get('models', [])
        except:
            return []

    async def unload_model(self, model: str) -> bool:
        """Unload a model by making it generate nothing (frees memory)"""
        logger.info(f"📤 Unloading model: {model}")
        try:
            proc = await asyncio.create_subprocess_exec(
                'curl', '-s', '-X', 'POST', f'{self.ollama_url}/api/generate',
                '-d', json.dumps({"model": model, "prompt": "", "keep_alive": "0"}),
                stdout=asyncio.subprocess.PIPE)
            await proc.communicate()
            return True
        except Exception as e:
            logger.error(f"Unload failed: {e}")
            return False

    async def preload_model(self, model: str) -> bool:
        """Preload a model into memory"""
        logger.info(f"📥 Preloading model: {model}")
        try:
            proc = await asyncio.create_subprocess_exec(
                'curl', '-s', '-X', 'POST', f'{self.ollama_url}/api/generate',
                '-d', json.dumps({"model": model, "prompt": "hi", "keep_alive": "5m"}),
                stdout=asyncio.subprocess.PIPE)
            await asyncio.wait_for(proc.communicate(), timeout=60)
            return True
        except Exception as e:
            logger.error(f"Preload failed: {e}")
            return False

    def determine_tier(self, memory: float) -> str:
        if memory < self.LOW_PRESSURE: return "heavy"
        elif memory < self.HIGH_PRESSURE: return "standard"
        elif memory < self.CRITICAL_PRESSURE: return "lightweight"
        else: return "minimal"

    async def swap_to_tier(self, tier: str):
        logger.info(f"🔄 Swapping to tier: {tier}")
        
        if tier == "minimal":
            # Unload everything except guardian
            for model in self.HEAVY + self.STANDARD:
                await self.unload_model(model)
            await self.preload_model("vjepa-guardian:latest")
            
        elif tier == "lightweight":
            for model in self.HEAVY:
                await self.unload_model(model)
            for model in self.LIGHTWEIGHT:
                await self.preload_model(model)
                
        elif tier == "standard":
            for model in self.HEAVY:
                await self.unload_model(model)
            await self.preload_model("phi3:latest")
            
        elif tier == "heavy":
            await self.preload_model("llama3:latest")
        
        self.current_tier = tier

    async def run(self, interval: float = 10.0):
        logger.info("🧠 MODEL HOT-SWAP INTELLIGENCE STARTED")
        
        while True:
            try:
                memory = self.get_memory_percent()
                new_tier = self.determine_tier(memory)
                
                if new_tier != self.current_tier:
                    logger.info(f"📊 Memory: {memory:.1f}% | Tier: {self.current_tier} → {new_tier}")
                    await self.swap_to_tier(new_tier)
                else:
                    logger.debug(f"📊 Memory: {memory:.1f}% | Tier: {self.current_tier} (stable)")
                    
            except Exception as e:
                logger.error(f"Hot-swap error: {e}")
            
            await asyncio.sleep(interval)

if __name__ == "__main__":
    asyncio.run(ModelHotSwap().run())
