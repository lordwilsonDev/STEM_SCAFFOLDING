#!/usr/bin/env python3
"""
ALERT ENGINE - Lord Protocol v2.0
Intelligent alerting with macOS notifications and cooldowns
"""
import asyncio, subprocess, time, json, logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "alerts.log"), logging.StreamHandler()])
logger = logging.getLogger("AlertEngine")

@dataclass
class AlertConfig:
    macos_notifications: bool = True
    terminal_bell: bool = True
    cooldown_sec: float = 60.0
    info_enabled: bool = True
    warning_enabled: bool = True
    critical_enabled: bool = True

class AlertEngine:
    def __init__(self, config: Optional[AlertConfig] = None):
        self.config = config or AlertConfig()
        self.last_alerts: Dict[str, datetime] = {}
        self.alert_history = []
    
    def should_alert(self, key: str) -> bool:
        """Check if alert cooldown has passed."""
        if key in self.last_alerts:
            elapsed = (datetime.now() - self.last_alerts[key]).total_seconds()
            return elapsed >= self.config.cooldown_sec
        return True
    
    def send_macos_notification(self, title: str, message: str, sound: bool = True):
        """Send macOS notification."""
        if not self.config.macos_notifications:
            return
        
        script = f'''
        display notification "{message}" with title "{title}" sound name "{"Sosumi" if sound else ""}"
        '''
        try:
            subprocess.run(['osascript', '-e', script], capture_output=True, timeout=5)
        except Exception as e:
            logger.error(f"Notification failed: {e}")
    
    def send_terminal_bell(self):
        """Sound terminal bell."""
        if self.config.terminal_bell:
            print('\a', end='', flush=True)
    
    def alert(self, level: str, title: str, message: str, key: Optional[str] = None):
        """Send an alert."""
        key = key or f"{level}:{title}"
        
        # Check if level is enabled
        if level == "info" and not self.config.info_enabled: return
        if level == "warning" and not self.config.warning_enabled: return
        if level == "critical" and not self.config.critical_enabled: return
        
        # Check cooldown
        if not self.should_alert(key):
            logger.debug(f"Alert {key} in cooldown")
            return
        
        # Record alert
        self.last_alerts[key] = datetime.now()
        self.alert_history.append({
            "timestamp": datetime.now().isoformat(),
            "level": level, "title": title, "message": message
        })
        
        # Log
        log_func = {"info": logger.info, "warning": logger.warning, "critical": logger.critical}.get(level, logger.info)
        log_func(f"🚨 [{level.upper()}] {title}: {message}")
        
        # Send notifications
        icons = {"info": "ℹ️", "warning": "⚠️", "critical": "🔴"}
        full_title = f"{icons.get(level, '')} {title}"
        
        self.send_macos_notification(full_title, message, sound=(level != "info"))
        
        if level in ["warning", "critical"]:
            self.send_terminal_bell()
    
    def info(self, title: str, message: str, key: Optional[str] = None):
        self.alert("info", title, message, key)
    
    def warning(self, title: str, message: str, key: Optional[str] = None):
        self.alert("warning", title, message, key)
    
    def critical(self, title: str, message: str, key: Optional[str] = None):
        self.alert("critical", title, message, key)

# Global instance
alerts = AlertEngine()

# Integration with health monitor
async def monitor_and_alert():
    """Monitor system and send alerts."""
    import socket
    
    CRITICAL_SERVICES = [
        ("guardian", 8080),
        ("ollama", 11434),
        ("redis", 6379),
    ]
    
    logger.info("🚨 Alert Engine started")
    
    while True:
        for name, port in CRITICAL_SERVICES:
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                result = sock.connect_ex(("127.0.0.1", port))
                sock.close()
                
                if result != 0:
                    alerts.critical("Service Down", f"{name} is not responding on port {port}", key=f"down:{name}")
            except:
                alerts.critical("Service Check Failed", f"Could not check {name}", key=f"check_fail:{name}")
        
        # Check memory from circuit breaker log
        try:
            log_file = Path.home() / "STEM_SCAFFOLDING" / "logs" / "circuit_breaker.log"
            if log_file.exists():
                content = log_file.read_text()
                last_lines = content.strip().split('\n')[-5:]
                
                for line in last_lines:
                    if "TRIPPED" in line:
                        alerts.warning("Circuit Tripped", "Circuit breaker is in TRIPPED state", key="breaker:tripped")
                        break
        except:
            pass
        
        await asyncio.sleep(30)

if __name__ == "__main__":
    # Demo
    alerts.info("Command Center", "Alert Engine initialized")
    asyncio.run(monitor_and_alert())
