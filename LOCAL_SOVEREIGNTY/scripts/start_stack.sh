#!/bin/bash
# ==============================================================================
# Local Sovereignty - AI Stack Startup Script
# ==============================================================================
# Starts CodeBrain (Port 8080) and Guardian (Port 8081)

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SERVERS_DIR="$SCRIPT_DIR/servers"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_header() {
    echo ""
    echo -e "${CYAN}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║  🧠 Local Sovereignty - AI Development Stack                  ║${NC}"
    echo -e "${CYAN}║  CodeBrain + Guardian on Apple Silicon                        ║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

check_dependencies() {
    echo -e "${YELLOW}📋 Checking dependencies...${NC}"
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}❌ Python3 not found${NC}"
        exit 1
    fi
    echo -e "   ${GREEN}✓${NC} Python3: $(python3 --version)"
    
    # Check MLX
    if python3 -c "import mlx" 2>/dev/null; then
        echo -e "   ${GREEN}✓${NC} MLX installed"
    else
        echo -e "   ${YELLOW}⚠${NC} MLX not installed. Installing..."
        pip install mlx-lm huggingface_hub
    fi
    
    # Check models
    if [ -d ~/models/codebrain ]; then
        echo -e "   ${GREEN}✓${NC} CodeBrain model found"
    else
        echo -e "   ${RED}✗${NC} CodeBrain model missing"
        echo -e "   ${YELLOW}   Run:${NC} huggingface-cli download mlx-community/Qwen2.5-Coder-14B-Instruct-4bit --local-dir ~/models/codebrain"
        CODEBRAIN_MISSING=1
    fi
    
    if [ -d ~/models/guardian ]; then
        echo -e "   ${GREEN}✓${NC} Guardian model found"
    else
        echo -e "   ${RED}✗${NC} Guardian model missing"
        echo -e "   ${YELLOW}   Run:${NC} huggingface-cli download mlx-community/Llama-Guard-3-1B-INT4 --local-dir ~/models/guardian"
        GUARDIAN_MISSING=1
    fi
    
    echo ""
}

start_codebrain() {
    echo -e "${YELLOW}🧠 Starting CodeBrain on Port 8080...${NC}"
    
    # Check if already running
    if lsof -i :8080 &>/dev/null; then
        echo -e "   ${YELLOW}⚠${NC} Port 8080 already in use"
        return
    fi
    
    python3 "$SERVERS_DIR/serve_codebrain.py" --port 8080 &
    CODEBRAIN_PID=$!
    echo $CODEBRAIN_PID > /tmp/codebrain.pid
    
    # Wait for startup
    sleep 3
    
    if curl -s http://127.0.0.1:8080/health | grep -q "healthy"; then
        echo -e "   ${GREEN}✓${NC} CodeBrain running (PID: $CODEBRAIN_PID)"
    else
        echo -e "   ${RED}✗${NC} CodeBrain failed to start"
    fi
}

start_guardian() {
    echo -e "${YELLOW}🛡️ Starting Guardian on Port 8081...${NC}"
    
    # Check if already running
    if lsof -i :8081 &>/dev/null; then
        echo -e "   ${YELLOW}⚠${NC} Port 8081 already in use"
        return
    fi
    
    python3 "$SERVERS_DIR/serve_guardian.py" --port 8081 &
    GUARDIAN_PID=$!
    echo $GUARDIAN_PID > /tmp/guardian.pid
    
    # Wait for startup
    sleep 2
    
    if curl -s http://127.0.0.1:8081/health | grep -q "healthy"; then
        echo -e "   ${GREEN}✓${NC} Guardian running (PID: $GUARDIAN_PID)"
    else
        echo -e "   ${RED}✗${NC} Guardian failed to start"
    fi
}

stop_services() {
    echo -e "${YELLOW}🛑 Stopping services...${NC}"
    
    if [ -f /tmp/codebrain.pid ]; then
        kill $(cat /tmp/codebrain.pid) 2>/dev/null || true
        rm -f /tmp/codebrain.pid
        echo -e "   ${GREEN}✓${NC} CodeBrain stopped"
    fi
    
    if [ -f /tmp/guardian.pid ]; then
        kill $(cat /tmp/guardian.pid) 2>/dev/null || true
        rm -f /tmp/guardian.pid
        echo -e "   ${GREEN}✓${NC} Guardian stopped"
    fi
    
    # Also kill by port
    lsof -ti:8080 | xargs kill -9 2>/dev/null || true
    lsof -ti:8081 | xargs kill -9 2>/dev/null || true
}

status_services() {
    echo -e "${YELLOW}📊 Service Status${NC}"
    echo ""
    
    if curl -s http://127.0.0.1:8080/health 2>/dev/null | grep -q "healthy"; then
        echo -e "   ${GREEN}✓${NC} CodeBrain (8080): Running"
        curl -s http://127.0.0.1:8080/health | python3 -m json.tool 2>/dev/null | head -5
    else
        echo -e "   ${RED}✗${NC} CodeBrain (8080): Stopped"
    fi
    
    echo ""
    
    if curl -s http://127.0.0.1:8081/health 2>/dev/null | grep -q "healthy"; then
        echo -e "   ${GREEN}✓${NC} Guardian (8081): Running"
        curl -s http://127.0.0.1:8081/health | python3 -m json.tool 2>/dev/null | head -5
    else
        echo -e "   ${RED}✗${NC} Guardian (8081): Stopped"
    fi
    
    echo ""
}

usage() {
    echo "Usage: $0 {start|stop|restart|status|download}"
    echo ""
    echo "Commands:"
    echo "  start    - Start CodeBrain and Guardian"
    echo "  stop     - Stop all services"
    echo "  restart  - Restart all services"
    echo "  status   - Show service status"
    echo "  download - Download required models"
    echo ""
}

download_models() {
    echo -e "${YELLOW}📥 Downloading models...${NC}"
    echo ""
    
    # Install huggingface-cli if needed
    if ! command -v huggingface-cli &> /dev/null; then
        pip install huggingface_hub
    fi
    
    echo -e "${CYAN}Downloading CodeBrain (Qwen2.5-Coder-14B-4bit)...${NC}"
    echo "   This is ~8.5GB, may take a while..."
    huggingface-cli download mlx-community/Qwen2.5-Coder-14B-Instruct-4bit --local-dir ~/models/codebrain
    
    echo ""
    echo -e "${CYAN}Downloading Guardian (Llama Guard 3-1B-INT4)...${NC}"
    echo "   This is ~440MB..."
    huggingface-cli download mlx-community/Llama-Guard-3-1B-INT4 --local-dir ~/models/guardian
    
    echo ""
    echo -e "${GREEN}✅ Models downloaded successfully!${NC}"
}

# Main
case "$1" in
    start)
        print_header
        check_dependencies
        start_codebrain
        start_guardian
        echo ""
        echo -e "${GREEN}✅ Local Sovereignty stack started!${NC}"
        echo ""
        echo "   CodeBrain: http://127.0.0.1:8080 (Code generation + FIM)"
        echo "   Guardian:  http://127.0.0.1:8081 (Security scanning)"
        echo ""
        echo "   Configure VSCode Continue extension to use these endpoints."
        ;;
    stop)
        print_header
        stop_services
        echo ""
        echo -e "${GREEN}✅ Services stopped${NC}"
        ;;
    restart)
        print_header
        stop_services
        sleep 2
        check_dependencies
        start_codebrain
        start_guardian
        echo ""
        echo -e "${GREEN}✅ Services restarted${NC}"
        ;;
    status)
        print_header
        status_services
        ;;
    download)
        print_header
        download_models
        ;;
    *)
        print_header
        usage
        exit 1
        ;;
esac
