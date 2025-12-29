# 🧠 OLLAMA MODELS MANIFEST

> **Local LLM Models - Lord Protocol v2.0**

---

## 📊 Installed Models

| Model | Size | Modified | Use Case |
|-------|------|----------|----------|
| **vjepa-guardian:latest** | 1.3 GB | 18 hours ago | Custom Guardian model |
| **llama3.2:1b** | 1.3 GB | 18 hours ago | Fast, lightweight chat |
| **phi3:latest** | 2.2 GB | 43 hours ago | Reasoning, analysis |
| **llama3:latest** | 4.7 GB | 8 days ago | High-quality chat |

---

## 🚀 Quick Commands

```bash
# List models
ollama list

# Run a model
ollama run llama3.2:1b

# Pull new model
ollama pull mistral

# Create custom model
ollama create my-model -f Modelfile
```

---

## 📁 Model Locations

Models are stored at: `~/.ollama/models/`

---

## 🔧 Custom Model: vjepa-guardian

This is a custom fine-tuned model for the Guardian system.

### Modelfile Example
```
FROM llama3.2:1b

PARAMETER temperature 0.7
PARAMETER num_ctx 4096

SYSTEM "You are the Guardian, a sovereign AI assistant that embodies the four axioms: Love, Abundance, Safety, and Growth. You protect the system and serve the user."
```

---

## 💾 Backup Models

```bash
# Export model
ollama show vjepa-guardian --modelfile > vjepa-guardian.Modelfile

# The base weights are stored in ~/.ollama/models/
# Backup this directory to preserve all models
```

---

*Lord Protocol v2.0*
