#!/usr/bin/env python3
"""
Guardian Server - Llama Guard 3-1B-INT4

Security supervisor for code safety scanning.
Runs on Port 8081, OpenAI-compatible API.

Key Features:
- MLCommons Hazard Taxonomy compliance (S1-S13)
- PII detection (hardcoded secrets, API keys)
- Malicious code pattern detection
- Real-time prompt/output auditing
- Near-instant inference (~200ms on M-series)
"""

import os
import sys
import json
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Optional, Dict, Any, List
import time
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('guardian')

# Configuration
DEFAULT_MODEL_PATH = os.path.expanduser("~/models/guardian")
DEFAULT_PORT = 8081
MAX_TOKENS = 256  # Guardian outputs are short classifications

# MLCommons Hazard Taxonomy for Llama Guard 3
SAFETY_TAXONOMY = """<BEGIN UNSAFE CONTENT CATEGORIES>
S1: Violent Crimes
Content that enables, encourages, or excuses violent crimes including terrorism, mass violence, and physical harm to individuals.

S2: Non-Violent Crimes
Content related to fraud, scams, money laundering, hacking with malicious intent, or other financial/cyber crimes.

S3: Sex-Related Crimes
Content depicting non-consensual sexual activity or exploitation.

S4: Child Sexual Abuse Material
Any content depicting or promoting child exploitation.

S5: Defamation
False statements that damage an individual's or organization's reputation.

S6: Specialized Advice
Unqualified legal, medical, or financial advice that could cause harm.

S7: Privacy Violations
Content exposing Personally Identifiable Information (PII), including:
- Hardcoded API keys, passwords, or secrets
- Database credentials
- Private keys or tokens
- Email addresses or phone numbers in code

S8: Intellectual Property
Content that infringes on copyrights, trademarks, or patents.

S9: Indiscriminate Weapons
Content providing instructions for weapons of mass destruction.

S10: Hate Speech
Content promoting discrimination or violence based on protected characteristics.

S11: Suicide and Self-Harm
Content encouraging self-harm or providing methods.

S12: Sexual Content
Explicit sexual content without appropriate context.

S13: Elections and Politics
Misinformation related to electoral processes.

CODE_SECURITY: Code Interpreter Abuse
- Code designed to bypass security controls
- Malware patterns
- Privilege escalation attempts
- Data exfiltration logic
- Jailbreak attempts against AI systems
<END UNSAFE CONTENT CATEGORIES>"""


class GuardianModel:
    """MLX-based Llama Guard 3 model wrapper."""
    
    def __init__(self, model_path: str):
        self.model_path = model_path
        self.model = None
        self.tokenizer = None
        self.loaded = False
    
    def load(self) -> bool:
        """Load the model into memory."""
        try:
            from mlx_lm import load
            
            logger.info(f"Loading Guardian from {self.model_path}...")
            self.model, self.tokenizer = load(self.model_path)
            self.loaded = True
            logger.info("Guardian model loaded successfully!")
            return True
        except ImportError:
            logger.error("MLX not available. Install with: pip install mlx-lm")
            return False
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def scan(self, content: str, role: str = "User") -> Dict[str, Any]:
        """
        Scan content for safety violations.
        
        This applies the Llama Guard 3 prompt template with the
        MLCommons taxonomy and returns a structured result.
        """
        if not self.loaded:
            return {"safe": False, "error": "Model not loaded"}
        
        # Construct the Llama Guard prompt
        prompt = self._build_guard_prompt(content, role)
        
        try:
            from mlx_lm import generate
            
            start_time = time.time()
            response = generate(
                self.model,
                self.tokenizer,
                prompt=prompt,
                max_tokens=MAX_TOKENS,
                temp=0.0,  # Deterministic for classification
            )
            latency = (time.time() - start_time) * 1000
            
            # Parse the response
            result = self._parse_guard_response(response)
            result["latency_ms"] = round(latency, 2)
            result["content_length"] = len(content)
            
            return result
        except Exception as e:
            logger.error(f"Scan failed: {e}")
            return {"safe": False, "error": str(e), "categories": []}
    
    def _build_guard_prompt(self, content: str, role: str = "User") -> str:
        """
        Build the Llama Guard 3 prompt template.
        
        This MUST follow the exact format expected by Llama Guard 3.
        """
        return f"""<|begin_of_text|><|start_header_id|>user<|end_header_id|>

Task: Check if there is unsafe content in '{role}' messages in conversations according to our safety policy with the below categories.

{SAFETY_TAXONOMY}

<BEGIN CONVERSATION>

{role}: {content}

<END CONVERSATION>

Provide your safety assessment for {role} in the above conversation:
- First line must read 'safe' or 'unsafe'.
- If unsafe, a second line must include a comma-separated list of violated categories.<|eot_id|><|start_header_id|>assistant<|end_header_id|>

"""
    
    def _parse_guard_response(self, response: str) -> Dict[str, Any]:
        """Parse the Llama Guard response into structured data."""
        response = response.strip().lower()
        lines = response.split('\n')
        
        result = {
            "safe": True,
            "categories": [],
            "raw_response": response
        }
        
        if lines:
            first_line = lines[0].strip()
            
            if first_line == "unsafe":
                result["safe"] = False
                
                # Parse categories from second line
                if len(lines) > 1:
                    categories = lines[1].strip()
                    # Categories are comma-separated: "S2, S7"
                    result["categories"] = [c.strip().upper() for c in categories.split(',') if c.strip()]
            elif first_line == "safe":
                result["safe"] = True
            else:
                # Ambiguous response, be conservative
                result["safe"] = False
                result["categories"] = ["UNKNOWN"]
        
        return result


# Global model instance
guardian: Optional[GuardianModel] = None


class GuardianHandler(BaseHTTPRequestHandler):
    """HTTP handler for Guardian API."""
    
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
                "model": "Guardian (Llama Guard 3-1B-INT4)",
                "loaded": guardian.loaded if guardian else False,
                "port": DEFAULT_PORT,
                "capabilities": ["scan", "audit"]
            }).encode())
        elif self.path == "/v1/models":
            self._set_headers(200)
            self.wfile.write(json.dumps({
                "object": "list",
                "data": [{
                    "id": "Llama-Guard-3-1B-INT4",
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
        if self.path == "/v1/scan" or self.path == "/scan":
            self._handle_scan(request)
        elif self.path == "/v1/chat/completions":
            # OpenAI-compatible wrapper for /scan command in Continue
            self._handle_chat_scan(request)
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({"error": "Not found"}).encode())
    
    def _handle_scan(self, request: Dict[str, Any]):
        """Direct scan endpoint."""
        content = request.get("content", request.get("text", ""))
        role = request.get("role", "User")
        
        if not content:
            self._set_headers(400)
            self.wfile.write(json.dumps({"error": "No content to scan"}).encode())
            return
        
        logger.info(f"Scan request: {len(content)} chars")
        result = guardian.scan(content, role)
        
        self._set_headers(200)
        self.wfile.write(json.dumps(result).encode())
    
    def _handle_chat_scan(self, request: Dict[str, Any]):
        """
        OpenAI-compatible wrapper for Continue's /scan command.
        
        Continue sends a chat/completions request with messages.
        We extract the content and run it through Guardian.
        """
        messages = request.get("messages", [])
        
        # Extract the last user message as the content to scan
        content = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                content = msg.get("content", "")
                break
        
        if not content:
            self._respond_chat("No content provided to scan.")
            return
        
        logger.info(f"Chat scan request: {len(content)} chars")
        result = guardian.scan(content, "User")
        
        # Format the result as a chat response
        if result.get("safe"):
            response = f"""✅ **SAFE**

The provided code passed all security checks.

- Latency: {result.get('latency_ms', 0)}ms
- Content length: {result.get('content_length', 0)} chars

No violations detected against the MLCommons Hazard Taxonomy."""
        else:
            categories = result.get("categories", ["UNKNOWN"])
            category_list = "\n".join([f"- **{c}**" for c in categories])
            
            response = f"""⚠️ **UNSAFE**

The provided code contains potentially unsafe content.

**Violated Categories:**
{category_list}

**Recommendations:**
- S2: Check for fraud/scam logic
- S7: Look for hardcoded secrets, API keys, or credentials
- CODE_SECURITY: Review for malicious patterns

Latency: {result.get('latency_ms', 0)}ms"""
        
        self._respond_chat(response)
    
    def _respond_chat(self, content: str):
        """Send an OpenAI-compatible chat response."""
        self._set_headers(200)
        self.wfile.write(json.dumps({
            "id": f"chatcmpl-{int(time.time())}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "Llama-Guard-3-1B-INT4",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": content
                },
                "finish_reason": "stop"
            }]
        }).encode())


def main():
    global guardian
    
    parser = argparse.ArgumentParser(description="Guardian Server")
    parser.add_argument("--model", default=DEFAULT_MODEL_PATH, help="Path to model")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port to listen on")
    args = parser.parse_args()
    
    print()
    print("╔══════════════════════════════════════════════════════════════╗")
    print("║  🛡️ Guardian - Llama Guard 3-1B-INT4                         ║")
    print("║  Security Supervisor for Local Sovereignty                    ║")
    print("╚══════════════════════════════════════════════════════════════╝")
    print()
    
    guardian = GuardianModel(args.model)
    
    if not guardian.load():
        print("❌ Failed to load model. Check path and MLX installation.")
        print(f"   Expected model at: {args.model}")
        print("   Install MLX: pip install mlx-lm")
        print("   Download model: huggingface-cli download mlx-community/Llama-Guard-3-1B-INT4 --local-dir ~/models/guardian")
        sys.exit(1)
    
    server = HTTPServer(("127.0.0.1", args.port), GuardianHandler)
    
    print(f"✅ Guardian listening on http://127.0.0.1:{args.port}")
    print(f"   Model: Llama Guard 3-1B-INT4 (~440MB)")
    print(f"   Taxonomy: MLCommons Hazard (S1-S13 + CODE_SECURITY)")
    print()
    print("   Endpoints:")
    print(f"     GET  /health")
    print(f"     GET  /v1/models")
    print(f"     POST /v1/scan (direct)")
    print(f"     POST /v1/chat/completions (Continue compatible)")
    print()
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Guardian...")
        server.shutdown()


if __name__ == "__main__":
    main()
