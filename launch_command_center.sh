#!/bin/bash
# ==============================================================================
# HOMARR COMMAND CENTER - Launch Script
# ==============================================================================
# Launches Homarr unified dashboard for MoIE Fortress
# ==============================================================================

set -e

# Colors
GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
NC='\033[0m'

STEM_ROOT="${HOME}/STEM_SCAFFOLDING"
HOMARR_PORT=7575

echo ""
echo -e "${CYAN}"
cat << 'EOF'
    ╔═══════════════════════════════════════════════════════════════════════════╗
    ║                                                                           ║
    ║     🏰 MoIE FORTRESS - COMMAND CENTER 🏰                                  ║
    ║                     Unified Control Panel                                 ║
    ║                                                                           ║
    ╚═══════════════════════════════════════════════════════════════════════════╝
EOF
echo -e "${NC}"

# Check if Homarr is already running
if docker ps -q -f name=homarr 2>/dev/null | grep -q .; then
    echo -e "${YELLOW}Homarr is already running. Stopping...${NC}"
    docker stop homarr 2>/dev/null || true
    docker rm homarr 2>/dev/null || true
fi

# Create config directories
mkdir -p ~/.homarr/configs ~/.homarr/icons ~/.homarr/data

# Copy config if exists
if [ -f "${STEM_ROOT}/homarr-config.json" ]; then
    cp "${STEM_ROOT}/homarr-config.json" ~/.homarr/configs/default.json 2>/dev/null || true
fi

echo -e "${GREEN}🚀 Launching Homarr Command Center...${NC}"
echo ""

# Launch Homarr
docker run -d \
  --name homarr \
  --restart unless-stopped \
  -p ${HOMARR_PORT}:7575 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -v ~/.homarr/configs:/app/data/configs \
  -v ~/.homarr/icons:/app/public/icons \
  -v ~/.homarr/data:/data \
  ghcr.io/ajnart/homarr:latest

# Wait for startup
echo "Waiting for Homarr to start..."
sleep 5

# Check if running
if docker ps -q -f name=homarr | grep -q .; then
    echo ""
    echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}  ✅ COMMAND CENTER ONLINE${NC}"
    echo -e "${GREEN}════════════════════════════════════════════════════════════════${NC}"
    echo ""
    echo -e "  🌐 Open in browser: ${CYAN}http://localhost:${HOMARR_PORT}${NC}"
    echo ""
    echo "  Your services are pre-configured:"
    echo "    🧠 AI: Ollama, MLX CodeBrain, Dashboard API"
    echo "    🏗️ Infra: Redis, PostgreSQL, WebSocket"
    echo "    📊 Monitoring: Trace Agent, Process Agent, Metrics"
    echo "    💻 Dev: Flask, Agent Services"
    echo ""
    
    # Open in browser
    open "http://localhost:${HOMARR_PORT}" 2>/dev/null || true
else
    echo -e "${YELLOW}⚠️  Homarr failed to start. Check Docker.${NC}"
    docker logs homarr
fi
