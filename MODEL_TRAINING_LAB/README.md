# 🧪 MODEL TRAINING LAB

> **Lord Protocol v2.0** - Local LLM Fine-Tuning on Apple Silicon

Train and fine-tune LLMs locally on your M4 Mac using Apple's MLX framework.

## ✨ Features

- **LoRA/QLoRA Fine-tuning** - Efficient training with reduced VRAM
- **Dataset Management** - Create datasets from Q&A pairs or conversations
- **Interactive CLI** - Easy-to-use training interface
- **Ollama Export** - Convert models for Ollama deployment
- **Memory Efficient** - Train 7B models on 16GB RAM!

---

## 🚀 Quick Start

```bash
# Install dependencies
chmod +x install.sh && ./install.sh

# Run interactive training lab
python3 src/training_lab.py
```

---

## 📊 Training Workflow

### 1. Create Dataset

```python
# Q&A pairs format
pairs = [
    ("What is Sovereign AI?", "Sovereign AI is a local-first AI stack..."),
    ("How does the circuit breaker work?", "The circuit breaker monitors memory..."),
]

# Conversations format
conversations = [
    {"messages": [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi! How can I help?"}
    ]}
]
```

### 2. Choose Base Model

| Model | Size | RAM Needed | Speed |
|-------|------|------------|-------|
| `Llama-3.2-1B-Instruct-4bit` | 1B | 4GB | ⚡ Fast |
| `Llama-3.2-3B-Instruct-4bit` | 3B | 6GB | ⚡ Fast |
| `Mistral-7B-Instruct-v0.3-4bit` | 7B | 8GB | 🔥 Balanced |
| `Llama-3.1-8B-Instruct-4bit` | 8B | 10GB | 💪 Powerful |

### 3. Train with LoRA

```bash
python3 -m mlx_lm.lora \
    --model mlx-community/Llama-3.2-1B-Instruct-4bit \
    --train \
    --data ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/datasets/my_data \
    --adapter-path ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/adapters/my_adapter \
    --batch-size 4 \
    --lora-layers 16 \
    --iters 500
```

### 4. Test Generation

```bash
python3 -m mlx_lm.generate \
    --model mlx-community/Llama-3.2-1B-Instruct-4bit \
    --adapter-path ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/adapters/my_adapter \
    --prompt "What is Sovereign AI?"
```

### 5. Fuse & Export

```bash
# Fuse adapters with base model
python3 -m mlx_lm.fuse \
    --model mlx-community/Llama-3.2-1B-Instruct-4bit \
    --adapter-path ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/adapters/my_adapter \
    --save-path ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/exports/my_model

# Convert to GGUF for Ollama (requires llama.cpp)
python3 ~/llama.cpp/convert_hf_to_gguf.py exports/my_model --outfile exports/my_model.gguf

# Create Ollama model
ollama create my-custom-model -f Modelfile
```

---

## 📁 Directory Structure

```
MODEL_TRAINING_LAB/
├── datasets/           # Training datasets (JSONL)
│   └── my_data/
│       ├── train.jsonl
│       ├── valid.jsonl
│       └── test.jsonl
├── models/             # Downloaded base models
├── adapters/           # Trained LoRA adapters
├── exports/            # Fused models & GGUF files
├── logs/               # Training logs
└── src/
    └── training_lab.py # Main training script
```

---

## 💡 Tips

1. **Start Small** - Use 1B model for testing, then scale up
2. **Quality Data** - Clean, diverse data > more data
3. **Monitor Memory** - The circuit breaker protects you!
4. **500-1000 Iterations** - Usually enough for domain adaptation
5. **Test Often** - Generate samples during training

---

## 🔧 Troubleshooting

**Out of Memory?**
- Reduce `batch-size` to 2 or 1
- Use fewer `lora-layers` (8 instead of 16)
- Use smaller model

**Slow Training?**
- Check thermal state (throttling)
- Close other memory-heavy apps
- Reduce `max-seq-length`

---

## 📚 Resources

- [MLX-LM GitHub](https://github.com/ml-explore/mlx-lm)
- [MLX Examples](https://github.com/ml-explore/mlx-examples)
- [LoRA Paper](https://arxiv.org/abs/2106.09685)

---

*Lord Protocol v2.0 - December 2025*
