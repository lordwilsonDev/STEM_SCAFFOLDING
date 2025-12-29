#!/bin/bash
# ==============================================================================
# V-JEPA Weight Downloader
# ==============================================================================
# Downloads Meta's V-JEPA2 weights and converts to MLX format

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
WEIGHTS_DIR="$SCRIPT_DIR/weights"

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  🧠 V-JEPA Weight Downloader                                  ║"
echo "║  Meta AI Research - Video Joint Embedding Predictive Arch    ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

mkdir -p "$WEIGHTS_DIR"
cd "$WEIGHTS_DIR"

# Available V-JEPA2 models
echo "Available models:"
echo "  1. vjepa2-vitl-fpc64-256  (ViT-L, 256px, recommended)"
echo "  2. vjepa2-vith-fpc64-256  (ViT-H, 256px, larger)"
echo "  3. vjepa2-vitg-fpc64-256  (ViT-G, 256px, largest)"
echo ""

MODEL="${1:-vjepa2-vitl-fpc64-256}"

# V-JEPA2 weights are hosted on HuggingFace
HF_REPO="facebook/vjepa2"
CHECKPOINT="${MODEL}.pth"

echo "📥 Downloading ${MODEL}..."

# Check if huggingface-cli is available
if command -v huggingface-cli &> /dev/null; then
    huggingface-cli download "$HF_REPO" "$CHECKPOINT" --local-dir "$WEIGHTS_DIR"
else
    echo "⚠️ huggingface-cli not found. Installing..."
    pip install huggingface_hub
    huggingface-cli download "$HF_REPO" "$CHECKPOINT" --local-dir "$WEIGHTS_DIR"
fi

echo ""
echo "✅ Weights downloaded to: $WEIGHTS_DIR/$CHECKPOINT"
echo ""

# Convert to MLX format
echo "🔄 Converting to MLX format..."

python3 << 'CONVERT_SCRIPT'
import torch
import numpy as np
import os

weights_dir = os.environ.get("WEIGHTS_DIR", "./weights")
checkpoint_file = os.path.join(weights_dir, "vjepa2-vitl-fpc64-256.pth")

if not os.path.exists(checkpoint_file):
    print(f"Checkpoint not found: {checkpoint_file}")
    exit(1)

print(f"Loading PyTorch checkpoint: {checkpoint_file}")
state_dict = torch.load(checkpoint_file, map_location="cpu")

# Extract encoder weights only
if "encoder" in state_dict:
    encoder_weights = state_dict["encoder"]
elif "model" in state_dict:
    encoder_weights = {k: v for k, v in state_dict["model"].items() if "encoder" in k}
else:
    encoder_weights = state_dict

print(f"Found {len(encoder_weights)} weight tensors")

# Convert to MLX-compatible format
mlx_weights = {}
for key, tensor in encoder_weights.items():
    # Convert to numpy
    arr = tensor.numpy()
    
    # Transpose linear weights: PyTorch (Out, In) -> MLX (In, Out)
    if "weight" in key and len(arr.shape) == 2:
        arr = arr.T
    
    mlx_weights[key] = arr

# Save as numpy archive
output_file = checkpoint_file.replace(".pth", "_mlx.npz")
np.savez(output_file, **mlx_weights)
print(f"✅ Saved MLX weights to: {output_file}")
print(f"   Total tensors: {len(mlx_weights)}")
CONVERT_SCRIPT

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  ✅ V-JEPA Weights Ready!                                     ║"
echo "║                                                               ║"
echo "║  Usage in Python:                                             ║"
echo "║    import mlx.core as mx                                      ║"
echo "║    weights = mx.load('weights/vjepa2-vitl-fpc64-256_mlx.npz')║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""
