#!/usr/bin/env python3
"""
CodeBrain Server - Qwen2.5-Coder-14B-Instruct (4-bit MLX)

High-intelligence generative coding assistant with Fill-In-The-Middle (FIM) support.
Runs on Port 8080, OpenAI-compatible API.

Key Features:
- FIM autocomplete using Qwen's special tokens
- Streaming responses
- Context window management (8192 default)
- Memory-optimized for Apple Silicon
"""

import os
import sys
import json
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional, Generator, List, Dict, Any
import threading
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('codebrain')

# Configuration
DEFAULT_MODEL_PATH = os.path.expanduser("~/models/codebrain")
DEFAULT_PORT = 8080
MAX_TOKENS = 2048
MAX_KV_SIZE = 8192  # Context window limit for 16GB RAM
TEMPERATURE = 0.7
TOP_P = 0.95

# Qwen FIM tokens
FIM_PREFIX = "<|fim_prefix|>"
FIM_SUFFIX = "<|fim_suffix|>"
FIM_MIDDLE = "<|fim_middle|>"

class CodeBrainModel:
    """MLX-based Qwen2.5-Coder model wrapper."""
    
    def __init__(self, model_path: str):
        self.model_path = model_path
        self.model = None
        self.tokenizer = None
        self.loaded = False
        
    def load(self) -> bool:
        """Load the model into memory."""
        try:
            from mlx_lm import load
            
            logger.info(f"Loading CodeBrain from {self.model_path}...")
            self.model, self.tokenizer = load(self.model_path)
            self.loaded = True
            logger.info("CodeBrain model loaded successfully!")
            return True
        except ImportError:
            logger.error("MLX not available. Install with: pip install mlx-lm")
            return False
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def generate_fim(self, prefix: str, suffix: str, max_tokens: int = MAX_TOKENS) -> str:
        """
        Generate Fill-In-The-Middle completion.
        
        This is the CRITICAL function for Copilot-style autocomplete.
        Uses Qwen's FIM tokens: <|fim_prefix|> prefix <|fim_suffix|> suffix <|fim_middle|>
        """
        if not self.loaded:
            return ""
        
        # Construct FIM prompt
        fim_prompt = f"{FIM_PREFIX}{prefix}{FIM_SUFFIX}{suffix}{FIM_MIDDLE}"
        
        try:
            from mlx_lm import generate
            
            response = generate(
                self.model,
                self.tokenizer,
                prompt=fim_prompt,
                max_tokens=max_tokens,
                temp=TEMPERATURE,
                top_p=TOP_P,
            )
            
            # Clean up response - remove any trailing FIM tokens
            if FIM_PREFIX in response:
                response = response.split(FIM_PREFIX)[0]
            if FIM_SUFFIX in response:
                response = response.split(FIM_SUFFIX)[0]
                
            return response.strip()
        except Exception as e:
            logger.error(f"FIM generation failed: {e}")
            return ""
    
    def generate_chat(self, messages: List[Dict[str, str]], max_tokens: int = MAX_TOKENS) -> Generator[str, None, None]:
        """
        Generate streaming chat response.
        
        Handles the chat/completions endpoint for refactoring requests.
        """
        if not self.loaded:
            yield ""
            return
        
        # Convert messages to prompt
        prompt = self._messages_to_prompt(messages)
        
        try:
            from mlx_lm import generate
            
            # For now, non-streaming
            response = generate(
                self.model,
                self.tokenizer,
                prompt=prompt,
                max_tokens=max_tokens,
                temp=TEMPERATURE,
                top_p=TOP_P,
            )
            yield response
        except Exception as e:
            logger.error(f"Chat generation failed: {e}")
            yield f"Error: {e}"
    
    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """Convert OpenAI-style messages to Qwen prompt format."""
        prompt_parts = []
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "system":
                prompt_parts.append(f"<|im_start|>system\n{content}<|im_end|>")
            elif role == "user":
                prompt_parts.append(f"<|im_start|>user\n{content}<|im_end|>")
            elif role == "assistant":
                prompt_parts.append(f"<|im_start|>assistant\n{content}<|im_end|>")
        
        # Add assistant prefix for generation
        prompt_parts.append("<|im_start|>assistant\n")
        
        return "\n".join(prompt_parts)


# Global model instance
codebrain: Optional[CodeBrainModel] = None


class CodeBrainHandler(BaseHTTPRequestHandler):
    """HTTP handler for OpenAI-compatible API."""
    
    def log_message(self, format, *args):
        logger.info(format % args)
    
    def _set_headers(self, status: int = 200, content_type: str = "application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.end_headers()
    
    def do_OPTIONS(self):
        self._set_headers(200)
    
    def do_GET(self):
        if self.path == "/health" or self.path == "/":
            self._set_headers(200)
            self.wfile.write(json.dumps({
                "status": "healthy",
                "model": "CodeBrain (Qwen2.5-Coder-14B)",
                "loaded": codebrain.loaded if codebrain else False,
                "port": DEFAULT_PORT,
                "capabilities": ["chat", "completions", "fim"]
            }).encode())
        elif self.path == "/v1/models":
            self._set_headers(200)
            self.wfile.write(json.dumps({
                "object": "list",
                "data": [{
                    "id": "Qwen2.5-Coder-14B-Instruct",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "local"
                }]
            }).encode())
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({"error": "Not found"}).encode())
    
    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length)
        
        try:
            request = json.loads(body)
        except json.JSONDecodeError:
            self._set_headers(400)
            self.wfile.write(json.dumps({"error": "Invalid JSON"}).encode())
            return
        
        # Route to appropriate handler
        if self.path == "/v1/completions":
            self._handle_completions(request)
        elif self.path == "/v1/chat/completions":
            self._handle_chat(request)
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({"error": "Not found"}).encode())
    
    def _handle_completions(self, request: Dict[str, Any]):
        """
        Handle /v1/completions - This is the FIM endpoint!
        
        Continue sends:
        - prompt: code before cursor (prefix)
        - suffix: code after cursor
        """
        prompt = request.get("prompt", "")
        suffix = request.get("suffix", "")
        max_tokens = request.get("max_tokens", MAX_TOKENS)
        
        if suffix:
            # FIM mode - this is autocomplete!
            logger.info(f"FIM request: prefix={len(prompt)} chars, suffix={len(suffix)} chars")
            completion = codebrain.generate_fim(prompt, suffix, max_tokens)
        else:
            # Standard completion
            logger.info(f"Standard completion: {len(prompt)} chars")
            completion = ""
            for chunk in codebrain.generate_chat([{"role": "user", "content": prompt}], max_tokens):
                completion += chunk
        
        self._set_headers(200)
        self.wfile.write(json.dumps({
            "id": f"cmpl-{int(time.time())}",
            "object": "text_completion",
            "created": int(time.time()),
            "model": "Qwen2.5-Coder-14B-Instruct",
            "choices": [{
                "text": completion,
                "index": 0,
                "finish_reason": "stop"
            }],
            "usage": {
                "prompt_tokens": len(prompt.split()),
                "completion_tokens": len(completion.split()),
                "total_tokens": len(prompt.split()) + len(completion.split())
            }
        }).encode())
    
    def _handle_chat(self, request: Dict[str, Any]):
        """Handle /v1/chat/completions - Chat/refactoring requests."""
        messages = request.get("messages", [])
        max_tokens = request.get("max_tokens", MAX_TOKENS)
        stream = request.get("stream", False)
        
        logger.info(f"Chat request: {len(messages)} messages, stream={stream}")
        
        if stream:
            self._stream_chat(messages, max_tokens)
        else:
            self._sync_chat(messages, max_tokens)
    
    def _sync_chat(self, messages: List[Dict], max_tokens: int):
        """Non-streaming chat response."""
        content = ""
        for chunk in codebrain.generate_chat(messages, max_tokens):
            content += chunk
        
        self._set_headers(200)
        self.wfile.write(json.dumps({
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "Qwen2.5-Coder-14B-Instruct",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content
                },
                "finish_reason": "stop"
            }]
        }).encode())
    
    def _stream_chat(self, messages: List[Dict], max_tokens: int):
        """Streaming chat response (SSE format)."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        
        for chunk in codebrain.generate_chat(messages, max_tokens):
            data = {
                "id": f"chatcmpl-{int(time.time())}",
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": "Qwen2.5-Coder-14B-Instruct",
                "choices": [{
                    "index": 0,
                    "delta": {"content": chunk},
                    "finish_reason": None
                }]
            }
            self.wfile.write(f"data: {json.dumps(data)}\n\n".encode())
            self.wfile.flush()
        
        # Send done message
        self.wfile.write(b"data: [DONE]\n\n")
        self.wfile.flush()


def main():
    global codebrain
    
    parser = argparse.ArgumentParser(description="CodeBrain Server")
    parser.add_argument("--model", default=DEFAULT_MODEL_PATH, help="Path to model")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on")
    parser.add_argument("--max-kv-size", type=int, default=MAX_KV_SIZE, help="Max context window")
    args = parser.parse_args()
    
    print()
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  🧠 CodeBrain - Qwen2.5-Coder-14B-Instruct                   ║")
    print("║  Local Sovereignty AI Development Stack                       ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print()
    
    codebrain = CodeBrainModel(args.model)
    
    if not codebrain.load():
        print("❌ Failed to load model. Check path and MLX installation.")
        print(f"   Expected model at: {args.model}")
        print("   Install MLX: pip install mlx-lm")
        print("   Download model: huggingface-cli download mlx-community/Qwen2.5-Coder-14B-Instruct-4bit --local-dir ~/models/codebrain")
        sys.exit(1)
    
    server = HTTPServer(("127.0.0.1", args.port), CodeBrainHandler)
    
    print(f"✅ CodeBrain listening on http://127.0.0.1:{args.port}")
    print(f"   Model: Qwen2.5-Coder-14B-Instruct (4-bit)")
    print(f"   Max KV Size: {args.max_kv_size}")
    print(f"   FIM Support: Enabled")
    print()
    print("   Endpoints:")
    print(f"     GET  /health")
    print(f"     GET  /v1/models")
    print(f"     POST /v1/completions (FIM)")
    print(f"     POST /v1/chat/completions")
    print()
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down CodeBrain...")
        server.shutdown()


if __name__ == "__main__":
    main()
