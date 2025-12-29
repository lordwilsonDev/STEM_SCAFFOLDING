#!/bin/bash
# Quick Setup Script - Install all dependencies and validate system
# Usage: ./setup.sh

set -e

echo "════════════════════════════════════════════════════════════════"
echo "  STEM_SCAFFOLDING + SWARM ORCHESTRATOR - QUICK SETUP"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python version: $PYTHON_VERSION"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo ""
    echo "[Setup] Creating virtual environment..."
    python3 -m venv venv
    echo "  ✓ Virtual environment created"
else
    echo "  ✓ Virtual environment exists"
fi

# Activate venv
echo ""
echo "[Setup] Activating virtual environment..."
source venv/bin/activate

# Install root dependencies
echo ""
echo "[Setup] Installing STEM_SCAFFOLDING dependencies..."
pip install -q -r requirements.txt
echo "  ✓ Root dependencies installed"

# Install swarm orchestrator dependencies  
if [ -f "swarm_orchestrator/requirements.txt" ]; then
    echo ""
    echo "[Setup] Installing Swarm Orchestrator dependencies..."
    pip install -q -r swarm_orchestrator/requirements.txt
    echo "  ✓ Swarm dependencies installed"
fi

# Make scripts executable
echo ""
echo "[Setup] Making scripts executable..."
chmod +x scaffold.py 2>/dev/null || true
chmod +x swarm_orchestrator/sovereignty 2>/dev/null || true
chmod +x swarm_orchestrator/lord_protocol_genesis.sh 2>/dev/null || true
chmod +x swarm_orchestrator/deploy_asitop.sh 2>/dev/null || true
chmod +x swarm_orchestrator/dashboard.py 2>/dev/null || true
chmod +x swarm_orchestrator/health_check.py 2>/dev/null || true
chmod +x swarm_orchestrator/backup.sh 2>/dev/null || true
chmod +x swarm_orchestrator/restore_backup.sh 2>/dev/null || true
echo "  ✓ Scripts are executable"

# Create data directories
echo ""
echo "[Setup] Creating data directories..."
mkdir -p swarm_orchestrator/data
mkdir -p swarm_orchestrator/logs
touch swarm_orchestrator/data/.gitkeep
touch swarm_orchestrator/logs/.gitkeep
echo "  ✓ Data directories ready"

# Run health check
echo ""
echo "[Setup] Running system health check..."
cd swarm_orchestrator
python3 health_check.py
cd ..

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  ✅ SETUP COMPLETE!"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Next steps:"
echo ""
echo "1. Activate venv (if not already active):"
echo "   source venv/bin/activate"
echo ""
echo "2. Test STEM Scaffolder:"
echo "   python3 scaffold.py --help"
echo ""
echo "3. Test Swarm Orchestrator:"
echo "   cd swarm_orchestrator"
echo "   python3 demo_sovereignty.py"
echo ""
echo "4. Check sovereignty score:"
echo "   ./sovereignty analyze"
echo ""
echo "For more info, see README.md or QUICKSTART.md"
echo ""
