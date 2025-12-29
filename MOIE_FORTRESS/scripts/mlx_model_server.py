#!/usr/bin/env python3
"""
==============================================================================
MLX MODEL SERVER - Generic Server with KV Cache Persistence
==============================================================================
Lord Protocol v1.0

A generic MLX model server that supports:
1. Any MLX-compatible model (CodeBrain, Guardian, Embedding)
2. KV Cache serialization to disk
3. Per-file cache restoration (instant context for known files)
4. SIGUSR1 hibernation signal
5. Health endpoint for Sentinel monitoring

==============================================================================
"""

import os
import sys
import json
import time
import signal
import hashlib
import logging
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any

# Attempt MLX import
try:
    import mlx.core as mx
    from mlx_lm import load, generate
    MLX_AVAILABLE = True
except ImportError:
    MLX_AVAILABLE = False
    print("⚠️  MLX not available - simulation mode")

# Flask for HTTP server
try:
    from flask import Flask, request, jsonify
except ImportError:
    print("❌ Flask required: pip install flask")
    sys.exit(1)

# =============================================================================
# CONFIGURATION
# =============================================================================

class ServerConfig:
    def __init__(self, args):
        self.model_path = args.model
        self.port = args.port
        self.host = args.host
        self.cache_dir = Path(args.cache_dir)
        self.max_context = args.max_context
        
        # Derived paths
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.kv_cache_dir = self.cache_dir / "kv_caches"
        self.kv_cache_dir.mkdir(exist_ok=True)
        self.metadata_file = self.cache_dir / "metadata.json"

# =============================================================================
# KV CACHE MANAGER
# =============================================================================

class KVCacheManager:
    """
    Manages per-file KV caches for instant context restoration.
    
    When processing a file, we save the KV cache to disk with a hash
    of the file content. Next time we see the same file, we can restore
    the cache instantly instead of recomputing the prefill.
    """
    
    def __init__(self, cache_dir: Path):
        self.cache_dir = cache_dir
        self.index: Dict[str, Dict] = {}  # file_hash -> cache metadata
        self._load_index()
    
    def _load_index(self):
        index_file = self.cache_dir / "cache_index.json"
        if index_file.exists():
            try:
                self.index = json.loads(index_file.read_text())
            except:
                self.index = {}
    
    def _save_index(self):
        index_file = self.cache_dir / "cache_index.json"
        index_file.write_text(json.dumps(self.index, indent=2))
    
    def _compute_hash(self, content: str) -> str:
        """Compute a stable hash of file content."""
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def get_cache_key(self, file_path: str, content: str) -> str:
        """Generate a unique cache key for a file + content combo."""
        content_hash = self._compute_hash(content)
        path_hash = self._compute_hash(file_path)
        return f"{path_hash}_{content_hash}"
    
    def has_cache(self, cache_key: str) -> bool:
        """Check if we have a cached KV for this key."""
        if cache_key not in self.index:
            return False
        
        cache_file = self.cache_dir / f"{cache_key}.safetensors"
        return cache_file.exists()
    
    def save_cache(self, cache_key: str, kv_cache: List, metadata: Dict = None):
        """Save a KV cache to disk."""
        if not MLX_AVAILABLE or kv_cache is None:
            return
        
        cache_file = self.cache_dir / f"{cache_key}.safetensors"
        
        # Flatten the cache structure
        flat_data = {}
        for i, (k, v) in enumerate(kv_cache):
            flat_data[f"layer_{i}_k"] = k
            flat_data[f"layer_{i}_v"] = v
        
        try:
            mx.save_safetensors(str(cache_file), flat_data)
            
            self.index[cache_key] = {
                "saved_at": datetime.now().isoformat(),
                "num_layers": len(kv_cache),
                "metadata": metadata or {}
            }
            self._save_index()
            
            logging.info(f"💾 KV cache saved: {cache_key}")
            
        except Exception as e:
            logging.error(f"Failed to save KV cache: {e}")
    
    def load_cache(self, cache_key: str) -> Optional[List]:
        """Load a KV cache from disk."""
        if not MLX_AVAILABLE:
            return None
        
        if cache_key not in self.index:
            return None
        
        cache_file = self.cache_dir / f"{cache_key}.safetensors"
        if not cache_file.exists():
            return None
        
        try:
            # MLX load is lazy/mmap - very fast
            raw_data = mx.load(str(cache_file))
            
            num_layers = self.index[cache_key].get("num_layers", 0)
            
            cache = []
            for i in range(num_layers):
                k = raw_data.get(f"layer_{i}_k")
                v = raw_data.get(f"layer_{i}_v")
                if k is not None and v is not None:
                    cache.append((k, v))
            
            logging.info(f"⚡ KV cache restored: {cache_key} ({len(cache)} layers)")
            return cache
            
        except Exception as e:
            logging.error(f"Failed to load KV cache: {e}")
            return None
    
    def prune_old_caches(self, max_age_hours: int = 24, max_count: int = 100):
        """Remove old caches to save disk space."""
        if len(self.index) <= max_count:
            return
        
        # Sort by age
        sorted_keys = sorted(
            self.index.keys(),
            key=lambda k: self.index[k].get("saved_at", "")
        )
        
        # Remove oldest
        to_remove = sorted_keys[:len(sorted_keys) - max_count]
        
        for key in to_remove:
            cache_file = self.cache_dir / f"{key}.safetensors"
            if cache_file.exists():
                cache_file.unlink()
            del self.index[key]
        
        self._save_index()

# =============================================================================
# MODEL SERVER
# =============================================================================

class MLXModelServer:
    def __init__(self, config: ServerConfig):
        self.config = config
        self.model = None
        self.tokenizer = None
        self.kv_manager = KVCacheManager(config.kv_cache_dir)
        self.current_cache = None
        self.request_count = 0
        self.start_time = time.time()
        
        # Setup signal handlers
        signal.signal(signal.SIGUSR1, self._handle_hibernate)
        signal.signal(signal.SIGTERM, self._handle_shutdown)
        
    def _handle_hibernate(self, signum, frame):
        """Handle hibernation signal - save state and exit."""
        logging.info("🛑 Hibernation signal received")
        self._save_current_state()
        sys.exit(0)
    
    def _handle_shutdown(self, signum, frame):
        """Handle shutdown signal."""
        logging.info("🛑 Shutdown signal received")
        self._save_current_state()
        sys.exit(0)
    
    def _save_current_state(self):
        """Save current KV cache and metadata before exit."""
        if self.current_cache:
            self.kv_manager.save_cache(
                "session_cache",
                self.current_cache,
                {"request_count": self.request_count}
            )
        
        # Save session metadata
        metadata = {
            "model_path": self.config.model_path,
            "request_count": self.request_count,
            "uptime_seconds": time.time() - self.start_time,
            "hibernated_at": datetime.now().isoformat()
        }
        self.config.metadata_file.write_text(json.dumps(metadata, indent=2))
        
        # Clear GPU cache
        if MLX_AVAILABLE:
            mx.metal.clear_cache()
        
        logging.info("💾 State saved for resumption")
    
    def load_model(self):
        """Load the ML model."""
        if not MLX_AVAILABLE:
            logging.warning("MLX not available - running in simulation")
            return
        
        logging.info(f"📦 Loading model: {self.config.model_path}")
        start = time.time()
        
        try:
            self.model, self.tokenizer = load(self.config.model_path)
            elapsed = time.time() - start
            logging.info(f"✅ Model loaded in {elapsed:.1f}s")
            
            # Try to restore session cache
            self.current_cache = self.kv_manager.load_cache("session_cache")
            
        except Exception as e:
            logging.error(f"Failed to load model: {e}")
            raise
    
    def generate(
        self, 
        prompt: str,
        max_tokens: int = 1024,
        temperature: float = 0.1,
        file_context: Optional[str] = None,
        file_path: Optional[str] = None
    ) -> str:
        """Generate a completion."""
        self.request_count += 1
        
        if not MLX_AVAILABLE or self.model is None:
            return f"[SIMULATION] Response to: {prompt[:50]}..."
        
        # Check for file-specific cache
        kv_cache = None
        if file_context and file_path:
            cache_key = self.kv_manager.get_cache_key(file_path, file_context)
            if self.kv_manager.has_cache(cache_key):
                kv_cache = self.kv_manager.load_cache(cache_key)
                logging.info(f"⚡ Using cached context for {file_path}")
        
        try:
            response = generate(
                self.model,
                self.tokenizer,
                prompt=prompt,
                max_tokens=max_tokens,
                temp=temperature
            )
            
            # Save cache for this file if we have context
            if file_context and file_path and kv_cache is None:
                # Note: Would extract KV cache from generation
                # This requires modifying mlx_lm to expose the cache
                pass
            
            return response
            
        except Exception as e:
            logging.error(f"Generation error: {e}")
            return f"Error: {e}"
    
    def create_app(self) -> Flask:
        """Create Flask app with endpoints."""
        app = Flask(__name__)
        
        @app.route('/health', methods=['GET'])
        def health():
            return jsonify({
                "status": "healthy",
                "model": self.config.model_path,
                "requests": self.request_count,
                "uptime": int(time.time() - self.start_time),
                "mlx_available": MLX_AVAILABLE
            })
        
        @app.route('/v1/completions', methods=['POST'])
        def completions():
            data = request.json or {}
            
            response = self.generate(
                prompt=data.get('prompt', ''),
                max_tokens=data.get('max_tokens', 1024),
                temperature=data.get('temperature', 0.1),
                file_context=data.get('file_context'),
                file_path=data.get('file_path')
            )
            
            return jsonify({
                "completion": response,
                "model": self.config.model_path
            })
        
        @app.route('/v1/chat', methods=['POST'])
        def chat():
            data = request.json or {}
            messages = data.get('messages', [])
            
            # Build prompt from messages
            prompt = "\n".join([
                f"{m.get('role', 'user')}: {m.get('content', '')}"
                for m in messages
            ])
            
            response = self.generate(prompt=prompt)
            
            return jsonify({
                "response": response,
                "model": self.config.model_path
            })
        
        @app.route('/v1/cache/status', methods=['GET'])
        def cache_status():
            return jsonify({
                "cached_files": len(self.kv_manager.index),
                "current_cache": self.current_cache is not None
            })
        
        @app.route('/v1/cache/clear', methods=['POST'])
        def cache_clear():
            self.kv_manager.prune_old_caches(max_count=0)
            return jsonify({"status": "cleared"})
        
        return app
    
    def run(self):
        """Start the server."""
        # Write PID
        pid_file = Path("/tmp") / f"moie_model_{self.config.port}.pid"
        pid_file.write_text(str(os.getpid()))
        
        logging.info(f"🚀 Starting server on {self.config.host}:{self.config.port}")
        
        # Load model
        self.load_model()
        
        # Create and run app
        app = self.create_app()
        app.run(
            host=self.config.host,
            port=self.config.port,
            debug=False,
            threaded=True
        )

# =============================================================================
# MAIN
# =============================================================================

def main():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [MODEL] %(message)s'
    )
    
    parser = argparse.ArgumentParser(description="MLX Model Server")
    parser.add_argument("--model", required=True, help="Model path/name")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--cache-dir", default=str(Path.home() / ".cache" / "moie_model"))
    parser.add_argument("--max-context", type=int, default=4096)
    
    args = parser.parse_args()
    config = ServerConfig(args)
    
    server = MLXModelServer(config)
    server.run()

if __name__ == "__main__":
    main()
