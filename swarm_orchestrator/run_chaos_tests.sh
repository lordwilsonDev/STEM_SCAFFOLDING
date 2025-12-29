#!/bin/bash
# Quick chaos test runner with pre-flight checks

set -e

echo "🔥 MCP SWARM - CHAOS TEST SUITE"
echo "================================"
echo ""

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Run ./setup.sh first."
    exit 1
fi

# Activate venv
source venv/bin/activate

# Check if data directory exists
mkdir -p data

echo "✅ Environment ready"
echo ""
echo "Running 4 chaos tests:"
echo "  1. ☠️  Chaos Kill - SIGKILL active worker"
echo "  2. 🌊 Flood - 100 simultaneous tasks"
echo "  3. ☠️  Poison Pill - Always-fail task"
echo "  4. 🔄 Coordinator Restart - Mid-run recovery"
echo ""
echo "This will take ~2-3 minutes..."
echo ""

# Run chaos tests
python chaos_tests.py

# Check exit code
if [ $? -eq 0 ]; then
    echo ""
    echo "🎉 ALL CHAOS TESTS PASSED!"
    echo "Production-grade sovereign status VALIDATED ✅"
else
    echo ""
    echo "⚠️  Some tests failed. Review logs above."
    exit 1
fi
