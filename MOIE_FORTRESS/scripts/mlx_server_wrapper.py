#!/usr/bin/env python3
"""
==============================================================================
MLX SERVER WRAPPER - State-Preserving LLM Server
==============================================================================
Lord Protocol v1.0

Wraps the MLX LLM server with:
1. Signal handling for graceful hibernation (SIGUSR1)
2. KV Cache serialization to disk
3. State restoration on startup
4. Zero-loss context preservation

USAGE:
    python mlx_server_wrapper.py

HIBERNATION:
    kill -SIGUSR1 $(cat /tmp/codebrain.pid)

==============================================================================
"""

import os
import sys
import json
import time
import signal
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime

# Attempt MLX import - graceful fallback if not installed
try:
    import mlx.core as mx
    from mlx_lm import load, generate
    MLX_AVAILABLE = True
except ImportError:
    MLX_AVAILABLE = False
    print("Warning: MLX not available - running in simulation mode")

# =============================================================================
# CONFIGURATION
# =============================================================================

@dataclass
class ServerConfig:
    MODEL_PATH: str = "mlx-community/Qwen2.5-Coder-7B-Instruct-4bit"
    HOST: str = "127.0.0.1"
    PORT: int = 8080
    CACHE_DIR: Path = Path.home() / ".cache" / "codebrain"
    SNAPSHOT_FILE: Path = CACHE_DIR / "kv_cache_snapshot.safetensors"
    METADATA_FILE: Path = CACHE_DIR / "snapshot_metadata.json"
    PID_FILE: Path = Path("/tmp/codebrain.pid")
    MAX_TOKENS: int = 1024
    TEMPERATURE: float = 0.1
    
    @classmethod
    def ensure_dirs(cls):
        cls.CACHE_DIR.mkdir(parents=True, exist_ok=True)

config = ServerConfig()
config.ensure_dirs()

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("CodeBrain")

# =============================================================================
# GLOBAL STATE
# =============================================================================

class GlobalState:
    model = None
    tokenizer = None
    current_cache: Optional[List[Tuple[Any, Any]]] = None
    current_tokens: List[int] = []
    conversation_history: List[Dict] = []
    is_hibernating: bool = False

state = GlobalState()

# =============================================================================
# KV CACHE SERIALIZATION
# =============================================================================

def flatten_cache(cache: List[Tuple[Any, Any]]) -> Dict[str, Any]:
    data = {}
    for i, (k, v) in enumerate(cache):
        data[f"layer_{i}_k"] = k
        data[f"layer_{i}_v"] = v
    return data

def unflatten_cache(data: Dict[str, Any], num_layers: int) -> List[Tuple[Any, Any]]:
    cache = []
    for i in range(num_layers):
        k_key = f"layer_{i}_k"
        v_key = f"layer_{i}_v"
        if k_key not in data or v_key not in data:
            break
        cache.append((data[k_key], data[v_key]))
    return cache

def save_state():
    global state
    logger.info("HIBERNATING - Saving state to disk...")
    start_time = time.time()
    
    metadata = {
        "timestamp": datetime.now().isoformat(),
        "tokens": state.current_tokens,
        "conversation": state.conversation_history,
        "model_path": config.MODEL_PATH
    }
    
    try:
        with open(config.METADATA_FILE, 'w') as f:
            json.dump(metadata, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to save metadata: {e}")
    
    if MLX_AVAILABLE and state.current_cache:
        try:
            flat_data = flatten_cache(state.current_cache)
            mx.save_safetensors(str(config.SNAPSHOT_FILE), flat_data)
        except Exception as e:
            logger.error(f"Failed to save KV cache: {e}")
    
    state.current_cache = None
    if MLX_AVAILABLE:
        mx.metal.clear_cache()
    
    logger.info(f"State saved in {time.time() - start_time:.2f}s")
    
    if config.PID_FILE.exists():
        config.PID_FILE.unlink()
    
    sys.exit(0)

def load_state():
    if not config.METADATA_FILE.exists():
        return None, [], []
    
    logger.info("RESUMING from snapshot...")
    cache, tokens, conversation = None, [], []
    
    try:
        with open(config.METADATA_FILE, 'r') as f:
            metadata = json.load(f)
        tokens = metadata.get("tokens", [])
        conversation = metadata.get("conversation", [])
    except Exception as e:
        logger.error(f"Failed to load metadata: {e}")
    
    if MLX_AVAILABLE and config.SNAPSHOT_FILE.exists():
        try:
            raw_data = mx.load(str(config.SNAPSHOT_FILE))
            num_layers = len(raw_data) // 2
            cache = unflatten_cache(raw_data, num_layers)
        except Exception as e:
            logger.error(f"Failed to load KV cache: {e}")
    
    return cache, tokens, conversation

# =============================================================================
# SIGNAL HANDLERS
# =============================================================================

def handle_hibernate_signal(signum, frame):
    logger.warning("SIGUSR1 received - Circuit Breaker triggered hibernation")
    state.is_hibernating = True
    save_state()

def handle_shutdown_signal(signum, frame):
    logger.info("Shutdown signal received")
    save_state()

signal.signal(signal.SIGUSR1, handle_hibernate_signal)
signal.signal(signal.SIGTERM, handle_shutdown_signal)
signal.signal(signal.SIGINT, handle_shutdown_signal)

# =============================================================================
# HTTP SERVER
# =============================================================================

def create_app():
    try:
        from flask import Flask, request, jsonify
    except ImportError:
        logger.error("Flask not available - install with: pip install flask")
        return None
    
    app = Flask(__name__)
    
    @app.route('/health', methods=['GET'])
    def health():
        return jsonify({
            "status": "healthy",
            "model": config.MODEL_PATH,
            "conversation_length": len(state.conversation_history),
            "has_cache": state.current_cache is not None
        })
    
    @app.route('/v1/completions', methods=['POST'])
    def completions():
        data = request.json or {}
        prompt = data.get('prompt', '')
        max_tokens = data.get('max_tokens', config.MAX_TOKENS)
        temperature = data.get('temperature', config.TEMPERATURE)
        
        if not MLX_AVAILABLE or state.model is None:
            return jsonify({"completion": "# MLX not loaded", "error": "unavailable"})
        
        try:
            response = generate(state.model, state.tokenizer, prompt=prompt, 
                              max_tokens=max_tokens, temp=temperature)
            return jsonify({"completion": response, "tokens": len(response.split())})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/v1/chat', methods=['POST'])
    def chat():
        data = request.json or {}
        messages = data.get('messages', [])
        state.conversation_history.extend(messages)
        
        prompt = "\n".join([f"{m['role']}: {m['content']}" for m in state.conversation_history])
        
        if not MLX_AVAILABLE or state.model is None:
            response = "Simulation mode - MLX not available."
        else:
            try:
                response = generate(state.model, state.tokenizer, prompt=prompt,
                                  max_tokens=config.MAX_TOKENS, temp=config.TEMPERATURE)
            except Exception as e:
                response = f"Error: {e}"
        
        state.conversation_history.append({"role": "assistant", "content": response})
        return jsonify({"response": response, "history_length": len(state.conversation_history)})
    
    @app.route('/v1/snapshot', methods=['POST'])
    def snapshot():
        save_state()
        return jsonify({"status": "saved"})
    
    return app

# =============================================================================
# MAIN
# =============================================================================

def main():
    # Write PID
    with open(config.PID_FILE, 'w') as f:
        f.write(str(os.getpid()))
    
    logger.info(f"CodeBrain Server starting (PID: {os.getpid()})")
    
    # Load previous state
    state.current_cache, state.current_tokens, state.conversation_history = load_state()
    
    # Load model (if MLX available)
    if MLX_AVAILABLE:
        try:
            logger.info(f"Loading model: {config.MODEL_PATH}")
            state.model, state.tokenizer = load(config.MODEL_PATH)
            logger.info("Model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
    
    # Start server
    app = create_app()
    if app:
        logger.info(f"Server ready at http://{config.HOST}:{config.PORT}")
        app.run(host=config.HOST, port=config.PORT, debug=False, threaded=True)
    else:
        logger.error("Failed to create app - check Flask installation")

if __name__ == "__main__":
    main()
