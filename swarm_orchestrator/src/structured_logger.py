#!/usr/bin/env python3
"""
Structured Logger - JSON Logging with Correlation IDs

Provides structured, machine-readable logging for production environments.
Compatible with ELK stack, Grafana Loki, and other log aggregation tools.

Features:
- JSON output format
- Correlation IDs for distributed tracing
- Contextual information
- Performance metrics
- Integration with existing logging
"""

import logging
import json
import time
import uuid
import sys
import traceback
from typing import Dict, Any, Optional
from datetime import datetime
from pathlib import Path
import threading


class StructuredLogger:
    """
    Structured JSON logger with correlation ID support.
    
    Usage:
        logger = StructuredLogger("my_component")
        
        # Simple log
        logger.info("Task started", task_id=123, user="alice")
        
        # With correlation
        with logger.correlation_context("request-abc"):
            logger.info("Processing request")
            logger.error("Failed", error_code=500)
    """
    
    def __init__(
        self,
        name: str,
        level: str = "INFO",
        output_file: Optional[str] = None,
        console: bool = True
    ):
        """
        Initialize structured logger.
        
        Args:
            name: Logger name (usually component/module name)
            level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            output_file: Optional file path for JSON logs
            console: Whether to also output to console
        """
        self.name = name
        self.level = getattr(logging, level.upper())
        self.output_file = output_file
        self.console = console
        
        # Thread-local storage for correlation IDs
        self._local = threading.local()
        
        # Setup file handler if specified
        if self.output_file:
            Path(self.output_file).parent.mkdir(parents=True, exist_ok=True)
            self.file_handle = open(self.output_file, 'a')
        else:
            self.file_handle = None
    
    def _get_correlation_id(self) -> Optional[str]:
        """Get current correlation ID from thread-local storage"""
        return getattr(self._local, 'correlation_id', None)
    
    def _set_correlation_id(self, correlation_id: str):
        """Set correlation ID in thread-local storage"""
        self._local.correlation_id = correlation_id
    
    def _clear_correlation_id(self):
        """Clear correlation ID"""
        if hasattr(self._local, 'correlation_id'):
            delattr(self._local, 'correlation_id')
    
    def correlation_context(self, correlation_id: Optional[str] = None):
        """
        Context manager for correlation ID.
        
        Usage:
            with logger.correlation_context("req-123"):
                logger.info("Processing")  # Will include correlation ID
        """
        return _CorrelationContext(self, correlation_id)
    
    def _format_log(
        self,
        level: str,
        message: str,
        extra: Dict[str, Any],
        exc_info: Optional[tuple] = None
    ) -> Dict[str, Any]:
        """
        Format log entry as structured JSON.
        
        Returns dict that will be serialized to JSON.
        """
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level,
            "logger": self.name,
            "message": message,
            "pid": os.getpid(),
            "thread": threading.current_thread().name
        }
        
        # Add correlation ID if present
        correlation_id = self._get_correlation_id()
        if correlation_id:
            log_entry["correlation_id"] = correlation_id
        
        # Add extra fields
        if extra:
            log_entry["context"] = extra
        
        # Add exception info if present
        if exc_info:
            log_entry["exception"] = {
                "type": exc_info[0].__name__,
                "message": str(exc_info[1]),
                "traceback": traceback.format_exception(*exc_info)
            }
        
        return log_entry
    
    def _output(self, log_entry: Dict[str, Any]):
        """Output log entry to configured destinations"""
        json_line = json.dumps(log_entry)
        
        # Write to file
        if self.file_handle:
            self.file_handle.write(json_line + "\n")
            self.file_handle.flush()
        
        # Write to console (optional, formatted for readability)
        if self.console:
            # Console gets a more human-readable format
            timestamp = log_entry["timestamp"]
            level = log_entry["level"]
            message = log_entry["message"]
            
            # Color coding
            colors = {
                "DEBUG": "\033[36m",     # Cyan
                "INFO": "\033[32m",      # Green
                "WARNING": "\033[33m",   # Yellow
                "ERROR": "\033[31m",     # Red
                "CRITICAL": "\033[35m"   # Magenta
            }
            reset = "\033[0m"
            
            color = colors.get(level, "")
            console_line = f"{color}[{timestamp}] {level:8s}{reset} {self.name} - {message}"
            
            # Add context if present
            if "context" in log_entry and log_entry["context"]:
                context_str = " | ".join(f"{k}={v}" for k, v in log_entry["context"].items())
                console_line += f" | {context_str}"
            
            print(console_line, file=sys.stderr)
    
    def _log(self, level: str, message: str, exc_info: Optional[tuple] = None, **kwargs):
        """Internal log method"""
        level_value = getattr(logging, level)
        
        if level_value >= self.level:
            log_entry = self._format_log(level, message, kwargs, exc_info)
            self._output(log_entry)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log("DEBUG", message, **kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log("INFO", message, **kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self._log("WARNING", message, **kwargs)
    
    def error(self, message: str, exc_info: bool = False, **kwargs):
        """
        Log error message.
        
        Args:
            message: Error message
            exc_info: Whether to include exception traceback
            **kwargs: Additional context
        """
        exc_info_data = sys.exc_info() if exc_info else None
        self._log("ERROR", message, exc_info=exc_info_data, **kwargs)
    
    def critical(self, message: str, exc_info: bool = False, **kwargs):
        """Log critical message"""
        exc_info_data = sys.exc_info() if exc_info else None
        self._log("CRITICAL", message, exc_info=exc_info_data, **kwargs)
    
    def metric(self, metric_name: str, value: float, unit: str = "", **kwargs):
        """
        Log a metric.
        
        Special log type for performance metrics.
        """
        self.info(
            f"Metric: {metric_name}",
            metric_name=metric_name,
            metric_value=value,
            metric_unit=unit,
            **kwargs
        )
    
    def close(self):
        """Close file handle"""
        if self.file_handle:
            self.file_handle.close()


class _CorrelationContext:
    """Context manager for correlation IDs"""
    
    def __init__(self, logger: StructuredLogger, correlation_id: Optional[str] = None):
        self.logger = logger
        self.correlation_id = correlation_id or str(uuid.uuid4())
    
    def __enter__(self):
        self.logger._set_correlation_id(self.correlation_id)
        return self.correlation_id
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.logger._clear_correlation_id()
        return False


# Integrate with standard Python logging
class StructuredLoggingHandler(logging.Handler):
    """
    Logging handler that outputs structured JSON.
    
    Usage:
        import logging
        
        handler = StructuredLoggingHandler("logs/structured.jsonl")
        logging.root.addHandler(handler)
        logging.root.setLevel(logging.INFO)
        
        logging.info("test", extra={"user_id": 123})
    """
    
    def __init__(self, output_file: str):
        super().__init__()
        self.output_file = output_file
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)
        self.file_handle = open(output_file, 'a')
    
    def emit(self, record: logging.LogRecord):
        """Emit a log record"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "pid": record.process,
            "thread": record.threadName
        }
        
        # Add extra fields
        if hasattr(record, '__dict__'):
            extra = {
                k: v for k, v in record.__dict__.items()
                if k not in ['name', 'msg', 'args', 'created', 'filename',
                           'funcName', 'levelname', 'levelno', 'lineno',
                           'module', 'msecs', 'pathname', 'process',
                           'processName', 'relativeCreated', 'stack_info',
                           'thread', 'threadName', 'exc_info', 'exc_text']
            }
            if extra:
                log_entry["context"] = extra
        
        # Add exception if present
        if record.exc_info:
            log_entry["exception"] = {
                "type": record.exc_info[0].__name__,
                "message": str(record.exc_info[1]),
                "traceback": traceback.format_exception(*record.exc_info)
            }
        
        json_line = json.dumps(log_entry)
        self.file_handle.write(json_line + "\n")
        self.file_handle.flush()
    
    def close(self):
        """Close file handle"""
        self.file_handle.close()
        super().close()


# Example usage
if __name__ == "__main__":
    import os
    
    # Create structured logger
    logger = StructuredLogger(
        "example_component",
        level="DEBUG",
        output_file="logs/structured_example.jsonl",
        console=True
    )
    
    # Basic logging
    logger.info("Application started", version="1.0.0", environment="dev")
    logger.debug("Debug information", config_loaded=True)
    
    # With correlation context
    with logger.correlation_context("req-12345") as corr_id:
        logger.info("Processing request", user_id=42, action="login")
        logger.info("Request validated")
        
        # Simulate error
        try:
            raise ValueError("Something went wrong")
        except Exception:
            logger.error("Request failed", exc_info=True, error_code=500)
    
    # Metrics
    logger.metric("request_duration_ms", 123.45, "ms", endpoint="/api/login")
    
    # Without correlation
    logger.info("Background task completed", task_id=99)
    
    logger.close()
    
    print("\n" + "="*60)
    print("Check logs/structured_example.jsonl for JSON output")
    print("="*60)
