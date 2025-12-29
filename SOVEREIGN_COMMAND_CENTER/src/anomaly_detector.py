#!/usr/bin/env python3
"""
ANOMALY DETECTOR - Lord Protocol v2.0
ML-based anomaly detection for system metrics
"""
import json, logging, time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
import statistics

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "anomaly.log"), logging.StreamHandler()])
logger = logging.getLogger("AnomalyDetector")

@dataclass
class MetricWindow:
    name: str
    values: deque
    window_size: int = 100
    
    def add(self, value: float):
        self.values.append(value)
        if len(self.values) > self.window_size:
            self.values.popleft()
    
    def mean(self) -> float:
        return statistics.mean(self.values) if self.values else 0
    
    def stdev(self) -> float:
        return statistics.stdev(self.values) if len(self.values) > 1 else 0
    
    def is_anomaly(self, value: float, threshold: float = 2.0) -> bool:
        """Check if value is anomalous (beyond threshold standard deviations)."""
        if len(self.values) < 10:
            return False
        mean = self.mean()
        stdev = self.stdev()
        if stdev == 0:
            return False
        z_score = abs(value - mean) / stdev
        return z_score > threshold

class AnomalyDetector:
    def __init__(self):
        self.windows: Dict[str, MetricWindow] = {}
        self.anomalies: List[Dict] = []
        self.initialize_windows()
    
    def initialize_windows(self):
        metrics = ["memory_percent", "cpu_percent", "service_latency", "breaker_transitions"]
        for m in metrics:
            self.windows[m] = MetricWindow(name=m, values=deque(maxlen=100))
    
    def add_sample(self, metric: str, value: float) -> Optional[Dict]:
        if metric not in self.windows:
            self.windows[metric] = MetricWindow(name=metric, values=deque(maxlen=100))
        
        window = self.windows[metric]
        is_anomaly = window.is_anomaly(value)
        window.add(value)
        
        if is_anomaly:
            anomaly = {
                "timestamp": datetime.now().isoformat(),
                "metric": metric,
                "value": value,
                "mean": window.mean(),
                "stdev": window.stdev(),
                "severity": self.calculate_severity(value, window.mean(), window.stdev())
            }
            self.anomalies.append(anomaly)
            logger.warning(f"🔍 ANOMALY: {metric}={value:.2f} (mean={window.mean():.2f}, σ={window.stdev():.2f})")
            return anomaly
        
        return None
    
    def calculate_severity(self, value: float, mean: float, stdev: float) -> str:
        if stdev == 0:
            return "low"
        z = abs(value - mean) / stdev
        if z > 4:
            return "critical"
        elif z > 3:
            return "high"
        elif z > 2:
            return "medium"
        return "low"
    
    def get_recent_anomalies(self, count: int = 20) -> List[Dict]:
        return self.anomalies[-count:]
    
    def get_stats(self) -> Dict:
        return {
            "windows": {name: {"mean": w.mean(), "stdev": w.stdev(), "samples": len(w.values)} 
                       for name, w in self.windows.items()},
            "total_anomalies": len(self.anomalies),
            "recent_anomalies": self.get_recent_anomalies(5)
        }

# Pattern detection
class PatternDetector:
    """Detects recurring patterns like memory spikes."""
    
    def __init__(self):
        self.patterns: Dict[str, Dict] = {}
        self.sequence_buffer: deque = deque(maxlen=50)
    
    def add_event(self, event_type: str):
        self.sequence_buffer.append((datetime.now(), event_type))
        self.detect_patterns()
    
    def detect_patterns(self):
        """Look for repeating sequences."""
        if len(self.sequence_buffer) < 10:
            return
        
        # Look for breaker trip patterns
        recent = list(self.sequence_buffer)[-20:]
        trip_count = sum(1 for _, e in recent if e == "breaker_trip")
        
        if trip_count >= 5:
            pattern = "frequent_breaker_trips"
            if pattern not in self.patterns:
                self.patterns[pattern] = {"first_seen": datetime.now().isoformat(), "count": 0}
            self.patterns[pattern]["count"] += 1
            self.patterns[pattern]["last_seen"] = datetime.now().isoformat()
            logger.warning(f"🔄 PATTERN DETECTED: {pattern} ({trip_count} trips in window)")
    
    def get_patterns(self) -> Dict:
        return self.patterns

# Global instances
detector = AnomalyDetector()
pattern_detector = PatternDetector()
