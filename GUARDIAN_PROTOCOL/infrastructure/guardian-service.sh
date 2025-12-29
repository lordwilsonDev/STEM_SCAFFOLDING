#!/bin/bash
# =============================================================================
# Guardian Protocol - Service Management Script
# =============================================================================
# Manages launchd services for Guardian Protocol components

set -e

GUARDIAN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LAUNCHD_DIR="$GUARDIAN_DIR/launchd"
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_header() {
    echo ""
    echo -e "${CYAN}╔══════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║  🛡️ Guardian Protocol - Service Manager                       ║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

usage() {
    echo "Usage: $0 {install|uninstall|start|stop|restart|status}"
    echo ""
    echo "Commands:"
    echo "  install   - Install launchd plists and start services"
    echo "  uninstall - Stop services and remove launchd plists"
    echo "  start     - Start all Guardian services"
    echo "  stop      - Stop all Guardian services"
    echo "  restart   - Restart all Guardian services"
    echo "  status    - Show status of all Guardian services"
    echo ""
}

install_services() {
    print_header
    echo -e "${YELLOW}📦 Installing Guardian Protocol services...${NC}"
    echo ""
    
    # Create LaunchAgents directory if it doesn't exist
    mkdir -p "$LAUNCH_AGENTS_DIR"
    
    # Install each plist
    for plist in "$LAUNCHD_DIR"/*.plist; do
        if [ -f "$plist" ]; then
            name=$(basename "$plist")
            echo -e "   Installing ${CYAN}$name${NC}..."
            cp "$plist" "$LAUNCH_AGENTS_DIR/"
            launchctl load "$LAUNCH_AGENTS_DIR/$name" 2>/dev/null || true
        fi
    done
    
    echo ""
    echo -e "${GREEN}✅ Services installed and started!${NC}"
    status_services
}

uninstall_services() {
    print_header
    echo -e "${YELLOW}🗑️ Uninstalling Guardian Protocol services...${NC}"
    echo ""
    
    for plist in com.guardian.*.plist; do
        full_path="$LAUNCH_AGENTS_DIR/$plist"
        if [ -f "$full_path" ]; then
            echo -e "   Uninstalling ${CYAN}$plist${NC}..."
            launchctl unload "$full_path" 2>/dev/null || true
            rm -f "$full_path"
        fi
    done
    
    echo ""
    echo -e "${GREEN}✅ Services uninstalled!${NC}"
}

start_services() {
    print_header
    echo -e "${YELLOW}🚀 Starting Guardian Protocol services...${NC}"
    echo ""
    
    # Start Redis first
    echo -e "   Starting Redis..."
    brew services start redis 2>/dev/null || redis-server --daemonize yes 2>/dev/null || true
    
    # Start V-JEPA bridge
    echo -e "   Starting V-JEPA Bridge..."
    launchctl start com.guardian.vjepa-bridge 2>/dev/null || \
        python3 "$GUARDIAN_DIR/vjepa_bridge_server.py" &
    
    sleep 1
    
    # Start Guardian Server
    echo -e "   Starting Guardian Server..."
    launchctl start com.guardian.server 2>/dev/null || \
        "$GUARDIAN_DIR/deployment/target/release/guardian-server" &
    
    echo ""
    echo -e "${GREEN}✅ Services started!${NC}"
    sleep 2
    status_services
}

stop_services() {
    print_header
    echo -e "${YELLOW}🛑 Stopping Guardian Protocol services...${NC}"
    echo ""
    
    launchctl stop com.guardian.server 2>/dev/null || true
    launchctl stop com.guardian.vjepa-bridge 2>/dev/null || true
    launchctl stop com.guardian.oracle127 2>/dev/null || true
    
    # Also kill any running processes
    pkill -f "guardian-server" 2>/dev/null || true
    pkill -f "vjepa_bridge_server" 2>/dev/null || true
    
    echo ""
    echo -e "${GREEN}✅ Services stopped!${NC}"
}

restart_services() {
    stop_services
    sleep 2
    start_services
}

status_services() {
    print_header
    echo -e "${YELLOW}📊 Guardian Protocol Service Status${NC}"
    echo ""
    
    # Check Redis
    if redis-cli ping 2>/dev/null | grep -q "PONG"; then
        echo -e "   ${GREEN}✓${NC} Redis (Motia Brain)     : ${GREEN}Running${NC}"
    else
        echo -e "   ${RED}✗${NC} Redis (Motia Brain)     : ${RED}Stopped${NC}"
    fi
    
    # Check V-JEPA Bridge
    if curl -s http://127.0.0.1:8765/health 2>/dev/null | grep -q "healthy"; then
        echo -e "   ${GREEN}✓${NC} V-JEPA Bridge (8765)    : ${GREEN}Running${NC}"
    else
        echo -e "   ${RED}✗${NC} V-JEPA Bridge (8765)    : ${RED}Stopped${NC}"
    fi
    
    # Check Guardian Server
    if curl -s http://127.0.0.1:8080/health 2>/dev/null | grep -q "healthy"; then
        echo -e "   ${GREEN}✓${NC} Guardian Server (8080)  : ${GREEN}Running${NC}"
    else
        echo -e "   ${RED}✗${NC} Guardian Server (8080)  : ${RED}Stopped${NC}"
    fi
    
    # Check Ollama
    if ollama list 2>/dev/null | grep -q "vjepa-guardian"; then
        echo -e "   ${GREEN}✓${NC} Ollama (vjepa-guardian) : ${GREEN}Available${NC}"
    else
        echo -e "   ${YELLOW}○${NC} Ollama (vjepa-guardian) : ${YELLOW}Not Loaded${NC}"
    fi
    
    echo ""
    echo -e "   Logs: /tmp/guardian-server.log"
    echo -e "         /tmp/vjepa-bridge.log"
    echo ""
}

# Main
case "$1" in
    install)
        install_services
        ;;
    uninstall)
        uninstall_services
        ;;
    start)
        start_services
        ;;
    stop)
        stop_services
        ;;
    restart)
        restart_services
        ;;
    status)
        status_services
        ;;
    *)
        print_header
        usage
        exit 1
        ;;
esac
