#!/usr/bin/env python3
"""
INTEGRATION HUB - Lord Protocol v2.0
Central integration point for external services
"""
import asyncio, json, logging, subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "integration.log"), logging.StreamHandler()])
logger = logging.getLogger("IntegrationHub")

@dataclass
class Webhook:
    name: str
    url: str
    events: List[str]
    secret: Optional[str] = None
    enabled: bool = True

@dataclass
class Integration:
    name: str
    type: str  # webhook, command, script
    config: Dict
    enabled: bool = True

class IntegrationHub:
    """Central hub for integrating with external services."""
    
    def __init__(self):
        self.webhooks: Dict[str, Webhook] = {}
        self.integrations: Dict[str, Integration] = {}
        self.event_handlers: Dict[str, List[Callable]] = {}
        self.event_log: List[Dict] = []
        
        # Register built-in integrations
        self.register_builtin()
    
    def register_builtin(self):
        """Register built-in integrations."""
        # macOS Shortcuts integration
        self.integrations['shortcuts'] = Integration(
            name='macOS Shortcuts',
            type='command',
            config={'command_prefix': 'shortcuts run'},
            enabled=True
        )
        
        # Notification integration
        self.integrations['notifications'] = Integration(
            name='macOS Notifications',
            type='command',
            config={'use_osascript': True},
            enabled=True
        )
    
    def register_webhook(self, webhook: Webhook):
        """Register a webhook."""
        self.webhooks[webhook.name] = webhook
        logger.info(f"📡 Webhook registered: {webhook.name} -> {webhook.url}")
    
    def register_handler(self, event: str, handler: Callable):
        """Register an event handler."""
        if event not in self.event_handlers:
            self.event_handlers[event] = []
        self.event_handlers[event].append(handler)
    
    async def emit(self, event: str, data: Dict):
        """Emit an event to all handlers and webhooks."""
        self.event_log.append({
            'timestamp': datetime.now().isoformat(),
            'event': event,
            'data': data
        })
        
        # Call local handlers
        for handler in self.event_handlers.get(event, []):
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                logger.error(f"Handler error for {event}: {e}")
        
        # Call webhooks
        for webhook in self.webhooks.values():
            if webhook.enabled and event in webhook.events:
                await self.call_webhook(webhook, event, data)
    
    async def call_webhook(self, webhook: Webhook, event: str, data: Dict):
        """Call a webhook."""
        try:
            payload = json.dumps({'event': event, 'data': data, 'timestamp': datetime.now().isoformat()})
            proc = await asyncio.create_subprocess_exec(
                'curl', '-s', '-X', 'POST', webhook.url,
                '-H', 'Content-Type: application/json',
                '-d', payload,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await asyncio.wait_for(proc.communicate(), timeout=10)
            logger.info(f"📡 Webhook called: {webhook.name}")
        except Exception as e:
            logger.error(f"Webhook error {webhook.name}: {e}")
    
    async def run_shortcut(self, shortcut_name: str, input_data: Optional[str] = None) -> Optional[str]:
        """Run a macOS Shortcut."""
        if not self.integrations.get('shortcuts', Integration('', '', {}, False)).enabled:
            return None
        
        try:
            cmd = ['shortcuts', 'run', shortcut_name]
            if input_data:
                cmd.extend(['-i', input_data])
            
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=30)
            
            if proc.returncode == 0:
                logger.info(f"⚡ Shortcut executed: {shortcut_name}")
                return stdout.decode() if stdout else None
            else:
                logger.error(f"Shortcut failed: {stderr.decode()}")
                return None
        except Exception as e:
            logger.error(f"Shortcut error: {e}")
            return None
    
    def send_notification(self, title: str, message: str, sound: bool = True):
        """Send a macOS notification."""
        sound_name = 'sound name "Sosumi"' if sound else ''
        script = f'display notification "{message}" with title "{title}" {sound_name}'
        try:
            subprocess.run(['osascript', '-e', script], capture_output=True, timeout=5)
            logger.info(f"🔔 Notification sent: {title}")
        except Exception as e:
            logger.error(f"Notification error: {e}")
    
    def get_event_log(self, count: int = 50) -> List[Dict]:
        """Get recent events."""
        return self.event_log[-count:]

# Singleton
hub = IntegrationHub()

# Convenience functions
async def emit(event: str, data: Dict):
    await hub.emit(event, data)

def notify(title: str, message: str):
    hub.send_notification(title, message)

async def shortcut(name: str, input_data: Optional[str] = None):
    return await hub.run_shortcut(name, input_data)
