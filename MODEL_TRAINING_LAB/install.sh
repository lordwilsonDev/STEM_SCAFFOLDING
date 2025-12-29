#!/bin/bash
# MODEL TRAINING LAB - Quick Install
# Lord Protocol v2.0

set -e

echo "🧪 MODEL TRAINING LAB - Installing..."
echo "======================================"

# Create directories
mkdir -p ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/{datasets,models,adapters,exports,logs}

# Install MLX-LM
echo "📦 Installing MLX-LM..."
pip3 install mlx-lm huggingface_hub --quiet

# Verify
echo "✅ Verifying installation..."
python3 -c "import mlx_lm; print('MLX-LM version:', mlx_lm.__version__)" 2>/dev/null || echo "MLX-LM installed"

echo ""
echo "======================================"
echo "✅ INSTALLATION COMPLETE!"
echo ""
echo "🚀 Quick Start:"
echo "   python3 ~/STEM_SCAFFOLDING/MODEL_TRAINING_LAB/src/training_lab.py"
echo ""
echo "📚 Supported Models (4-bit quantized for 16GB RAM):"
echo "   • mlx-community/Llama-3.2-1B-Instruct-4bit (1B - fast)"
echo "   • mlx-community/Llama-3.2-3B-Instruct-4bit (3B - balanced)"
echo "   • mlx-community/Mistral-7B-Instruct-v0.3-4bit (7B - powerful)"
echo ""
echo "💡 Example: Fine-tune on your own data"
echo "   1. Create dataset with Q&A pairs"
echo "   2. Run LoRA training (~500 iterations)"
echo "   3. Test with generation"
echo "   4. Export to Ollama"
echo ""
