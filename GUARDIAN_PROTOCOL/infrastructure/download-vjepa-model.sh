#!/bin/bash
# =============================================================================
# Download V-JEPA ViT-L Model Checkpoint
# =============================================================================
# Downloads the official V-JEPA model from Meta AI Research

set -e

GUARDIAN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
MODELS_DIR="$GUARDIAN_DIR/models"

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  🧠 V-JEPA Model Downloader                                   ║"
echo "║  ViT-L/16 - 1024 embedding dimensions                        ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

mkdir -p "$MODELS_DIR"
cd "$MODELS_DIR"

# Available models:
# - vitl16.pth.tar (ViT-L, 224x224) - Recommended
# - vith16.pth.tar (ViT-H, 224x224) - Larger
# - vith16-384.pth.tar (ViT-H, 384x384) - Highest quality

MODEL_URL="https://dl.fbaipublicfiles.com/jepa/vitl16/vitl16.pth.tar"
MODEL_FILE="vitl16.pth.tar"

if [ -f "$MODEL_FILE" ]; then
    echo "✓ Model already exists: $MODELS_DIR/$MODEL_FILE"
    echo "  Size: $(du -h "$MODEL_FILE" | cut -f1)"
else
    echo "📥 Downloading V-JEPA ViT-L model..."
    echo "   URL: $MODEL_URL"
    echo ""
    
    curl -L -o "$MODEL_FILE" "$MODEL_URL"
    
    echo ""
    echo "✓ Downloaded: $MODELS_DIR/$MODEL_FILE"
    echo "  Size: $(du -h "$MODEL_FILE" | cut -f1)"
fi

# Also download Kinetics-400 probe if desired
echo ""
read -p "Download K400 evaluation probe? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    PROBE_URL="https://dl.fbaipublicfiles.com/jepa/vitl16/k400-probe.pth.tar"
    PROBE_FILE="k400-probe.pth.tar"
    
    if [ -f "$PROBE_FILE" ]; then
        echo "✓ Probe already exists"
    else
        echo "📥 Downloading K400 probe..."
        curl -L -o "$PROBE_FILE" "$PROBE_URL"
        echo "✓ Downloaded: $PROBE_FILE"
    fi
fi

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  ✅ V-JEPA Model Ready!                                       ║"
echo "║                                                               ║"
echo "║  To use the model:                                            ║"
echo "║  export VJEPA_MODEL=$MODELS_DIR/$MODEL_FILE                   ║"
echo "║                                                               ║"
echo "║  Or add to vjepa_bridge_server.py:                           ║"
echo "║  python3 vjepa_bridge_server.py --model $MODEL_FILE          ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""
