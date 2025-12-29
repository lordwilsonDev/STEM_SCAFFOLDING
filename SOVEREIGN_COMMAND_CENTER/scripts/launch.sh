#!/bin/bash
# ==============================================================================
# SOVEREIGN COMMAND CENTER - Master Launcher
# ==============================================================================
# Lord Protocol v2.0
# Starts all Command Center services in the correct order
# ==============================================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT_DIR="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$ROOT_DIR/logs"
PID_DIR="$ROOT_DIR/pids"

mkdir -p "$LOG_DIR" "$PID_DIR"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

print_banner() {
    echo -e "${CYAN}"
    echo "╔══════════════════════════════════════════════════════════════╗"
    echo "║           🏰 SOVEREIGN COMMAND CENTER v2.0 🏰               ║"
    echo "║                    Lord Protocol                             ║"
    echo "╚══════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

log() {
    echo -e "${GREEN}[$(date '+%H:%M:%S')]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[$(date '+%H:%M:%S')] ⚠️  $1${NC}"
}

error() {
    echo -e "${RED}[$(date '+%H:%M:%S')] ❌ $1${NC}"
}

check_dependencies() {
    log "Checking dependencies..."
    
    # Python
    if ! command -v python3 &> /dev/null; then
        error "Python3 not found"
        exit 1
    fi
    
    # Redis
    if ! redis-cli ping &> /dev/null; then
        warn "Redis not running, starting..."
        redis-server --daemonize yes
        sleep 2
    fi
    
    log "✅ Dependencies OK"
}

start_service() {
    local name=$1
    local script=$2
    local log_file="$LOG_DIR/${name}.log"
    local pid_file="$PID_DIR/${name}.pid"
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if kill -0 "$pid" 2>/dev/null; then
            warn "$name already running (PID: $pid)"
            return 0
        fi
    fi
    
    log "Starting $name..."
    cd "$ROOT_DIR/src"
    nohup python3 "$script" > "$log_file" 2>&1 &
    echo $! > "$pid_file"
    log "✅ $name started (PID: $!)"
}

start_all() {
    print_banner
    check_dependencies
    
    echo ""
    log "🚀 Starting Command Center services..."
    echo ""
    
    # 1. Telemetry Aggregator (core)
    start_service "telemetry" "telemetry_aggregator.py"
    sleep 1
    
    # 2. Health Monitor
    start_service "health_monitor" "health_monitor.py"
    sleep 1
    
    # 3. Auto Recovery
    start_service "auto_recovery" "auto_recovery.py"
    sleep 1
    
    # 4. Model Hot-Swap
    start_service "model_hotswap" "model_hotswap.py"
    sleep 1
    
    # 5. Load Balancer
    start_service "load_balancer" "load_balancer.py"
    
    echo ""
    log "═══════════════════════════════════════════════════════════"
    log "✅ All services started!"
    echo ""
    log "📊 Dashboard:     http://localhost:8888"
    log "📡 API:           http://localhost:8888/api/telemetry"
    log "🔌 WebSocket:     ws://localhost:8888/ws"
    echo ""
    log "📁 Logs:          $LOG_DIR"
    log "📁 PIDs:          $PID_DIR"
    log "═══════════════════════════════════════════════════════════"
}

stop_all() {
    log "🛑 Stopping Command Center services..."
    
    for pid_file in "$PID_DIR"/*.pid; do
        if [ -f "$pid_file" ]; then
            local name=$(basename "$pid_file" .pid)
            local pid=$(cat "$pid_file")
            if kill -0 "$pid" 2>/dev/null; then
                kill "$pid"
                log "Stopped $name (PID: $pid)"
            fi
            rm -f "$pid_file"
        fi
    done
    
    log "✅ All services stopped"
}

status() {
    echo ""
    log "📊 Command Center Status"
    echo ""
    
    for pid_file in "$PID_DIR"/*.pid; do
        if [ -f "$pid_file" ]; then
            local name=$(basename "$pid_file" .pid)
            local pid=$(cat "$pid_file")
            if kill -0 "$pid" 2>/dev/null; then
                echo -e "  ${GREEN}●${NC} $name (PID: $pid)"
            else
                echo -e "  ${RED}●${NC} $name (dead)"
            fi
        fi
    done
    echo ""
}

# Main
case "${1:-start}" in
    start)
        start_all
        ;;
    stop)
        stop_all
        ;;
    restart)
        stop_all
        sleep 2
        start_all
        ;;
    status)
        status
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status}"
        exit 1
        ;;
esac
