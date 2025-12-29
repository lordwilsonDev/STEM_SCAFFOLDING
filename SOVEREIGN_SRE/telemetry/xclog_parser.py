#!/usr/bin/env python3
"""
XCLogParser Integration - Build Failure Detection

Monitors Xcode build logs in real-time to detect failures before user sees them.
Parses .xcactivitylog binary files into structured failure events.
"""

import subprocess
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import logging
import time

logger = logging.getLogger("XCLogParser")


@dataclass
class BuildFailure:
    """Structured build failure from XCLogParser"""
    timestamp: float
    file_path: str
    line_number: int
    error_type: str  # error, warning, note
    message: str
    compiler: str  # swiftc, clang, ld
    target: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "file": self.file_path,
            "line": self.line_number,
            "type": self.error_type,
            "message": self.message,
            "compiler": self.compiler,
            "target": self.target
        }


class XCLogMonitor:
    """
    Monitors Xcode build logs for failures.
    
    Uses XCLogParser CLI if available, otherwise parses raw logs.
    """
    
    def __init__(self, derived_data_path: Optional[Path] = None):
        self.derived_data_path = derived_data_path or (
            Path.home() / "Library/Developer/Xcode/DerivedData"
        )
        self.xclogparser_available = self._check_xclogparser()
        self.last_check_time = 0.0
        
    def _check_xclogparser(self) -> bool:
        """Check if XCLogParser CLI is installed"""
        try:
            result = subprocess.run(
                ["which", "xclogparser"],
                capture_output=True,
                text=True
            )
            available = result.returncode == 0
            
            if available:
                logger.info("✓ XCLogParser CLI found")
            else:
                logger.warning("⚠️ XCLogParser not found - using fallback parser")
            
            return available
        except Exception as e:
            logger.error(f"Error checking for XCLogParser: {e}")
            return False
    
    def get_recent_activity_logs(self, since: float = 0.0) -> List[Path]:
        """Find .xcactivitylog files modified since timestamp"""
        activity_logs = []
        
        if not self.derived_data_path.exists():
            return activity_logs
        
        # Find all .xcactivitylog files
        for log_file in self.derived_data_path.rglob("*.xcactivitylog"):
            if log_file.stat().st_mtime > since:
                activity_logs.append(log_file)
        
        return activity_logs
    
    def parse_with_xclogparser(self, log_file: Path) -> List[BuildFailure]:
        """Parse log using XCLogParser CLI"""
        failures = []
        
        try:
            # Run xclogparser
            result = subprocess.run(
                ["xclogparser", "parse", "--file", str(log_file), "--output", "json"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                logger.error(f"XCLogParser failed: {result.stderr}")
                return failures
            
            # Parse JSON output
            data = json.loads(result.stdout)
            
            # Extract errors and warnings
            for error in data.get("errors", []):
                failures.append(BuildFailure(
                    timestamp=time.time(),
                    file_path=error.get("file", ""),
                    line_number=error.get("line", 0),
                    error_type="error",
                    message=error.get("message", ""),
                    compiler=error.get("compiler", "unknown"),
                    target=error.get("target", "")
                ))
            
            for warning in data.get("warnings", []):
                failures.append(BuildFailure(
                    timestamp=time.time(),
                    file_path=warning.get("file", ""),
                    line_number=warning.get("line", 0),
                    error_type="warning",
                    message=warning.get("message", ""),
                    compiler=warning.get("compiler", "unknown"),
                    target=warning.get("target", "")
                ))
        
        except subprocess.TimeoutExpired:
            logger.error(f"XCLogParser timeout on {log_file}")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse XCLogParser JSON: {e}")
        except Exception as e:
            logger.error(f"Unexpected error parsing log: {e}")
        
        return failures
    
    def parse_fallback(self, log_file: Path) -> List[BuildFailure]:
        """
        Fallback parser for raw log files.
        
        Looks for common error patterns in text output.
        """
        failures = []
        
        try:
            # For .xcactivitylog, we'd need to decode the binary format
            # For now, look for companion .txt files or use xcodebuild -json
            
            # This is a simplified version - production would need full binary parsing
            logger.warning(f"Fallback parser not fully implemented for {log_file}")
            
        except Exception as e:
            logger.error(f"Fallback parser error: {e}")
        
        return failures
    
    def monitor(self) -> List[BuildFailure]:
        """
        Check for new build failures since last check.
        
        Returns:
            List of BuildFailure objects
        """
        all_failures = []
        current_time = time.time()
        
        # Get logs modified since last check
        recent_logs = self.get_recent_activity_logs(since=self.last_check_time)
        
        logger.info(f"Found {len(recent_logs)} recent build logs")
        
        for log_file in recent_logs:
            if self.xclogparser_available:
                failures = self.parse_with_xclogparser(log_file)
            else:
                failures = self.parse_fallback(log_file)
            
            all_failures.extend(failures)
        
        self.last_check_time = current_time
        
        if all_failures:
            logger.info(f"📊 Detected {len(all_failures)} build issues")
        
        return all_failures


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    monitor = XCLogMonitor()
    
    print("Monitoring Xcode build logs...")
    print("Make a build in Xcode to test detection\n")
    
    while True:
        failures = monitor.monitor()
        
        for failure in failures:
            print(f"\n🔴 {failure.error_type.upper()}: {failure.message}")
            print(f"   File: {failure.file_path}:{failure.line_number}")
            print(f"   Compiler: {failure.compiler}")
        
        time.sleep(5)
