#!/bin/bash
# Setup script for MCP Swarm Orchestrator

set -e

echo "🚀 MCP Swarm Orchestrator - Setup"
echo "=================================="

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo "✅ Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "To use the swarm orchestrator:"
echo "  1. Activate the venv: source venv/bin/activate"
echo "  2. Run the coordinator: python src/coordinator.py"
echo "  3. Or run the dashboard: python src/sci_dashboard.py"
echo ""
echo "Example tasks:"
echo "  python -c 'import asyncio; from src.coordinator import Coordinator; asyncio.run(Coordinator().start())'"
