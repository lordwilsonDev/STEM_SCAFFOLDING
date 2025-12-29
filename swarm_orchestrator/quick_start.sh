#!/bin/bash
# Quick Start - MCP Swarm Orchestrator with Telemetry Sovereignty

echo "🌊 MCP SWARM ORCHESTRATOR - QUICK START"
echo "========================================"
echo ""

cd /Users/lordwilson/STEM_SCAFFOLDING/swarm_orchestrator

# 1. Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

echo ""
echo "Choose what to run:"
echo ""
echo "1. 🧪 Quick Test (5 tasks, 15 seconds)"
echo "2. 🚀 Run Coordinator (interactive, Ctrl+C to stop)"
echo "3. 📊 Run with Live Dashboard (SCI)"
echo "4. 🔥 Run Chaos Tests (validates resilience)"
echo "5. 📈 Telemetry Test Only (sovereignty score)"
echo ""
read -p "Enter choice (1-5): " choice

case $choice in
  1)
    echo ""
    echo "🧪 Running quick test..."
    python test_telemetry.py
    ;;
  2)
    echo ""
    echo "🚀 Starting coordinator (Ctrl+C to stop)..."
    python src/coordinator.py
    ;;
  3)
    echo ""
    echo "📊 Starting SCI Dashboard..."
    python src/sci_dashboard.py
    ;;
  4)
    echo ""
    echo "🔥 Running chaos tests..."
    python chaos_tests.py
    ;;
  5)
    echo ""
    echo "📈 Testing telemetry sovereignty only..."
    python src/telemetry_sovereignty.py
    ;;
  *)
    echo "Invalid choice. Run ./quick_start.sh again."
    exit 1
    ;;
esac

echo ""
echo "✅ Done!"
