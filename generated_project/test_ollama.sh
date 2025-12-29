#!/bin/bash
# Quick test script to verify Ollama setup

set -e

echo "🔍 Checking Ollama installation..."

# Check if ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama not installed"
    echo "   Install with: brew install ollama"
    exit 1
fi

echo "✅ Ollama installed"

# Check if ollama is running
if curl -s http://localhost:11434/api/tags &> /dev/null; then
    echo "✅ Ollama is running on localhost:11434"
    
    # List available models
    echo ""
    echo "📦 Available models:"
    curl -s http://localhost:11434/api/tags | python3 -c "import sys, json; models = json.load(sys.stdin).get('models', []); [print(f\"  - {m['name']}\") for m in models]" 2>/dev/null || echo "  (Could not list models)"
    
    # Test a simple completion
    echo ""
    echo "🧪 Testing completion..."
    response=$(curl -s http://localhost:11434/api/generate -d '{
      "model": "codellama:7b",
      "prompt": "Say hello in Swift code",
      "stream": false
    }' 2>/dev/null)
    
    if [ $? -eq 0 ]; then
        echo "✅ Ollama API working!"
    else
        echo "⚠️  API test inconclusive"
    fi
    
else
    echo "❌ Ollama not running"
    echo ""
    echo "Start Ollama with:"
    echo "  ollama serve"
    echo ""
    echo "Then pull a model:"
    echo "  ollama pull codellama:7b"
    exit 1
fi

echo ""
echo "🎉 Ollama is ready for the Swift app!"
