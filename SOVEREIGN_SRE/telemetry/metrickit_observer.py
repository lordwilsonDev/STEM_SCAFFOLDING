#!/usr/bin/env python3
"""
MetricKit Observer - Runtime Crash & Performance Monitoring

Aggregates MetricKit crash reports and performance histograms.
Detects hangs, memory issues, and runtime crashes.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import subprocess

logger = logging.getLogger("MetricKit")


@dataclass
class CrashReport:
    """Structured crash report from MetricKit"""
    timestamp: float
    exception_type: str
    exception_reason: str
    thread_name: str
    stack_trace: List[str]
    virtual_memory_region: str
    application_version: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "type": self.exception_type,
            "reason": self.exception_reason,
            "thread": self.thread_name,
            "trace": self.stack_trace,
            "memory": self.virtual_memory_region,
            "version": self.application_version
        }


@dataclass
class PerformanceMetric:
    """Performance histogram from MetricKit"""
    metric_name: str  # hang_time, disk_write, memory_suspension
    histogram: Dict[str, int]  # bucket → count
    average_value: float
    max_value: float


class MetricKitObserver:
    """
    Passive observer for MetricKit data.
    
    Watches for crash logs and performance reports in:
    ~/Library/Logs/DiagnosticReports/MetricKit/
    """
    
    def __init__(self):
        self.metrickit_path = Path.home() / "Library/Logs/DiagnosticReports/MetricKit"
        self.last_check_time = 0.0
        
        # Ensure directory exists
        if not self.metrickit_path.exists():
            logger.warning(f"MetricKit directory not found: {self.metrickit_path}")
    
    def get_recent_reports(self, since: float = 0.0) -> List[Path]:
        """Find MetricKit JSON reports modified since timestamp"""
        reports = []
        
        if not self.metrickit_path.exists():
            return reports
        
        for report_file in self.metrickit_path.rglob("*.json"):
            if report_file.stat().st_mtime > since:
                reports.append(report_file)
        
        return reports
    
    def parse_crash_report(self, report_path: Path) -> Optional[CrashReport]:
        """Parse MetricKit crash report JSON"""
        try:
            with open(report_path, 'r') as f:
                data = json.load(f)
            
            # Extract crash data
            exception = data.get("exception", {})
            
            crash = CrashReport(
                timestamp=data.get("timestamp", 0.0),
                exception_type=exception.get("type", "Unknown"),
                exception_reason=exception.get("reason", ""),
                thread_name=exception.get("thread", "main"),
                stack_trace=exception.get("stackTrace", []),
                virtual_memory_region=exception.get("vmRegion", ""),
                application_version=data.get("appVersion", "")
            )
            
            return crash
        
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse MetricKit JSON: {e}")
        except Exception as e:
            logger.error(f"Error parsing crash report: {e}")
        
        return None
    
    def parse_performance_metrics(self, report_path: Path) -> List[PerformanceMetric]:
        """Parse MetricKit performance histograms"""
        metrics = []
        
        try:
            with open(report_path, 'r') as f:
                data = json.load(f)
            
            # Extract performance data
            perf_data = data.get("performance", {})
            
            # Hang duration histogram
            hang_data = perf_data.get("hangTime", {})
            if hang_data:
                metrics.append(PerformanceMetric(
                    metric_name="hang_time",
                    histogram=hang_data.get("histogram", {}),
                    average_value=hang_data.get("average", 0.0),
                    max_value=hang_data.get("max", 0.0)
                ))
            
            # Disk write histogram
            disk_data = perf_data.get("diskWrites", {})
            if disk_data:
                metrics.append(PerformanceMetric(
                    metric_name="disk_write",
                    histogram=disk_data.get("histogram", {}),
                    average_value=disk_data.get("average", 0.0),
                    max_value=disk_data.get("max", 0.0)
                ))
            
            # Memory suspension
            memory_data = perf_data.get("memorySuspension", {})
            if memory_data:
                metrics.append(PerformanceMetric(
                    metric_name="memory_suspension",
                    histogram=memory_data.get("histogram", {}),
                    average_value=memory_data.get("average", 0.0),
                    max_value=memory_data.get("max", 0.0)
                ))
        
        except Exception as e:
            logger.error(f"Error parsing performance metrics: {e}")
        
        return metrics
    
    def monitor(self) -> Dict[str, Any]:
        """
        Check for new crashes and performance data.
        
        Returns:
            Dict with 'crashes' and 'performance' lists
        """
        current_time = datetime.now().timestamp()
        
        recent_reports = self.get_recent_reports(since=self.last_check_time)
        
        crashes = []
        all_performance_metrics = []
        
        for report_path in recent_reports:
            # Parse crash data
            crash = self.parse_crash_report(report_path)
            if crash:
                crashes.append(crash)
                logger.warning(f"🔴 Crash detected: {crash.exception_type}")
            
            # Parse performance metrics
            perf_metrics = self.parse_performance_metrics(report_path)
            all_performance_metrics.extend(perf_metrics)
        
        self.last_check_time = current_time
        
        return {
            "crashes": crashes,
            "performance": all_performance_metrics
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    observer = MetricKitObserver()
    
    print("Monitoring MetricKit reports...")
    print("Crash your app or let it run to collect performance data\n")
    
    while True:
        data = observer.monitor()
        
        for crash in data["crashes"]:
            print(f"\n💥 CRASH: {crash.exception_type}")
            print(f"   Reason: {crash.exception_reason}")
            print(f"   Thread: {crash.thread_name}")
        
        for metric in data["performance"]:
            if metric.max_value > 0:
                print(f"\n📊 {metric.metric_name}: avg={metric.average_value:.2f}, max={metric.max_value:.2f}")
        
        import time
        time.sleep(10)
