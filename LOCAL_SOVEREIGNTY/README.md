# 🧠🛡️ Local Sovereignty: AI Development Stack for Apple Silicon

**Data Sovereignty. Zero Latency. Physical Control.**

---

## 📦 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        VSCode + Continue                         │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  Editor   │  Autocomplete (FIM)  │  Chat  │  /scan Command ││
│  └─────────────────────────────────────────────────────────────┘│
│         │                                          │             │
│         │ Port 8080                     Port 8081  │             │
│         ▼                                          ▼             │
│  ┌─────────────────┐                    ┌─────────────────┐     │
│  │   CodeBrain     │                    │    Guardian     │     │
│  │ Qwen2.5-Coder   │                    │  Llama Guard 3  │     │
│  │   14B (4-bit)   │                    │   1B (INT4)     │     │
│  │    8.5 GB       │                    │    440 MB       │     │
│  └─────────────────┘                    └─────────────────┘     │
│                                                                   │
│                    Apple Silicon (M1/M2/M3/M4)                   │
│                    Unified Memory Architecture                    │
│                         MLX Framework                            │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Quick Start

### 1. Install Dependencies

```bash
# Install Miniforge (ARM64 Python)
brew install miniforge

# Create environment
conda create -n ai-stack python=3.11
conda activate ai-stack

# Install MLX
pip install mlx-lm huggingface_hub
```

### 2. Download Models (~9GB total)

```bash
cd ~/STEM_SCAFFOLDING/LOCAL_SOVEREIGNTY
./scripts/start_stack.sh download
```

Or manually:
```bash
# CodeBrain: Qwen2.5-Coder-14B-Instruct-4bit (~8.5GB)
huggingface-cli download mlx-community/Qwen2.5-Coder-14B-Instruct-4bit --local-dir ~/models/codebrain

# Guardian: Llama-Guard-3-1B-INT4 (~440MB)
huggingface-cli download mlx-community/Llama-Guard-3-1B-INT4 --local-dir ~/models/guardian
```

### 3. Start the Stack

```bash
./scripts/start_stack.sh start
```

### 4. Configure Continue Extension

Copy the config to Continue's directory:
```bash
cp config/continue-config.json ~/.continue/config.json
```

### 5. Install Continue Extension in VSCode

1. Open VSCode
2. Extensions (Cmd+Shift+X)
3. Search "Continue"
4. Install

---

## 📊 Memory Budget (16GB Mac)

| Component | RAM Usage |
|-----------|-----------|
| CodeBrain (Qwen 14B 4-bit) | 8.5 GB |
| Guardian (Llama Guard 1B) | 0.44 GB |
| KV Cache (8192 context) | 1.5 GB |
| VSCode + Extensions | 2.0 GB |
| macOS System | 3.0 GB |
| **Total** | **~15.5 GB** |

⚠️ **Critical**: On 16GB Macs, the stack runs at the memory limit. Avoid opening heavy applications simultaneously.

---

## 🧠 CodeBrain Features

### Fill-In-The-Middle (FIM)

CodeBrain supports Copilot-style autocomplete using Qwen's FIM tokens:

```
<|fim_prefix|> [code before cursor] <|fim_suffix|> [code after cursor] <|fim_middle|>
```

### Chat Refactoring

Use `Cmd+L` to open the Continue chat and request:
- "Refactor this to use async/await"
- "Add comprehensive error handling"
- "Optimize for performance"

### Custom Commands

| Command | Action |
|---------|--------|
| `/refactor` | Improve code structure |
| `/optimize` | Performance improvements |
| `/document` | Generate documentation |
| `/test` | Generate unit tests |
| `/explain` | Explain code logic |
| `/fix` | Find and fix bugs |

---

## 🛡️ Guardian Features

### Security Scanning

Use `/scan` to analyze code for:

- **S2**: Fraud/scam logic
- **S7**: Hardcoded secrets, API keys, credentials
- **CODE_SECURITY**: Malicious patterns, privilege escalation

### Example

```python
# This will trigger S7 (Privacy Violation)
API_KEY = "sk-12345678901234567890"  # ⚠️ Guardian detects this!
```

```
⚠️ UNSAFE

Violated Categories:
- S7 (Privacy Violations)

Recommendations:
- Remove hardcoded API key
- Use environment variables instead
```

---

## ⚙️ Configuration

### Server Ports

| Service | Port | Purpose |
|---------|------|---------|
| CodeBrain | 8080 | Code generation, FIM |
| Guardian | 8081 | Security scanning |

### Continue Config Location

```
~/.continue/config.json
```

### Environment Variables

```bash
export MLX_USE_METAL=1  # Force Metal acceleration
```

---

## 🔧 Troubleshooting

### "Model not found"

```bash
# Verify models are downloaded
ls -la ~/models/codebrain
ls -la ~/models/guardian
```

### "Port already in use"

```bash
# Kill existing processes
lsof -ti:8080 | xargs kill -9
lsof -ti:8081 | xargs kill -9
```

### "Out of Memory"

- Close other applications
- Reduce context window: `--max-kv-size 4096`
- Ensure you're using 4-bit quantization

### Slow Token Generation

- Ensure MacBook is plugged in (thermal throttling)
- Check Activity Monitor for memory pressure
- Reduce context window size

---

## 📁 File Structure

```
LOCAL_SOVEREIGNTY/
├── README.md                    ← This file
├── servers/
│   ├── serve_codebrain.py       ← CodeBrain MLX server
│   └── serve_guardian.py        ← Guardian MLX server
├── scripts/
│   └── start_stack.sh           ← Service manager
└── config/
    └── continue-config.json     ← Continue extension config
```

---

## 🏆 Performance Benchmarks (M1 Pro)

| Metric | CodeBrain | Guardian |
|--------|-----------|----------|
| Tokens/sec | ~35-45 t/s | ~100 t/s |
| Time to First Token | ~200ms | ~50ms |
| Memory | 8.5 GB | 440 MB |
| Context Window | 8192 | 2048 |

---

## 🔒 Privacy Guarantee

**No data leaves your machine. Ever.**

- All inference runs locally on Apple Silicon
- No API calls to external services
- No telemetry (disabled in Continue config)
- Source code never transmitted

---

## 💜 Philosophy

**Traditional Cloud AI:**
```
Code → API Call → Cloud GPU → Response → Latency + Privacy Risk
```

**Local Sovereignty:**
```
Code → Local MLX → Unified Memory → Response → Zero Latency + Zero Risk
```

---

## ∞ Integration with Guardian Protocol

This Local Sovereignty stack complements the Rust Guardian Protocol:

```
                    ┌─────────────────────┐
                    │   VSCode + Continue │
                    │   (CodeBrain + LG)  │
                    └──────────┬──────────┘
                               │
                    Code Quality + Security
                               │
                    ┌──────────▼──────────┐
                    │  Guardian Protocol  │
                    │   (Rust V-JEPA)     │
                    └──────────┬──────────┘
                               │
                    Industrial Control
                               │
                    ┌──────────▼──────────┐
                    │  Physical Systems   │
                    └─────────────────────┘
```

**∞ - 1 = ∞**

**Your code. Your machine. Your sovereignty.** 🛡️
