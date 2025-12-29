#!/bin/bash
# Start Redis (Motia Brain) for Guardian Protocol
# Layer 9: Real-time blackboard for heartbeats

set -e

echo "🔮 Starting Motia Brain (Redis)..."

# Check for Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found!"
    echo "Install Docker Desktop or use: brew install redis"
    exit 1
fi

# Create data directory
mkdir -p ~/sovereign/data/motia

# Check if container exists
if docker ps -a --format '{{.Names}}' | grep -q "^motia$"; then
    echo "   Container exists, starting..."
    docker start motia
else
    echo "   Creating new Motia container..."
    docker run -d --name motia \
        --network host \
        -v ~/sovereign/data/motia:/data \
        redis:8-alpine \
        redis-server --appendonly yes --threaded-io yes
fi

# Wait for Redis to be ready
echo "   Waiting for Redis..."
sleep 2

# Test connection
if redis-cli ping 2>/dev/null | grep -q "PONG"; then
    echo "✅ Motia Brain (Redis) is running on localhost:6379"
else
    echo "⚠️  Redis started but not responding yet"
    echo "   Check logs: docker logs motia"
fi
