#!/bin/bash
# ==============================================================================
# FORTRESS DEPLOY - Complete System Deployment Script
# ==============================================================================
# Lord Protocol v1.0 - Level 8 Full Deployment
#
# This script deploys the complete MoIE Fortress + Sovereign Stack:
#
# 1. GENESIS: Crystallize 12-layer ontology
# 2. SUBSTRATE: Boot core systems
# 3. DAEMONS: Start Circuit Breaker, Immune System, Model Sentinel
# 4. XCODEGEN: Regenerate deterministic project
# 5. CODEBRAIN: Start AI with TimeWarp persistence
# 6. DASHBOARD: Launch Sovereign monitoring
#
# ==============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m'

# Paths
STEM_ROOT="${HOME}/STEM_SCAFFOLDING"
SOVEREIGN_ROOT="${STEM_ROOT}/SOVEREIGN_STACK"
MOIE_ROOT="${STEM_ROOT}/MOIE_FORTRESS"
LOGS_DIR="${STEM_ROOT}/logs"
PIDS_DIR="${STEM_ROOT}/pids"

mkdir -p "${LOGS_DIR}" "${PIDS_DIR}"

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
LOG_FILE="${LOGS_DIR}/deploy_${TIMESTAMP}.log"

# Logging
log() {
    echo -e "${BLUE}[$(date +%H:%M:%S)]${NC} $1" | tee -a "${LOG_FILE}"
}

log_success() {
    echo -e "${GREEN}✓${NC} $1" | tee -a "${LOG_FILE}"
}

log_warning() {
    echo -e "${YELLOW}!${NC} $1" | tee -a "${LOG_FILE}"
}

log_error() {
    echo -e "${RED}✗${NC} $1" | tee -a "${LOG_FILE}"
}

phase() {
    echo "" | tee -a "${LOG_FILE}"
    echo -e "${PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}" | tee -a "${LOG_FILE}"
    echo -e "${PURPLE}  $1${NC}" | tee -a "${LOG_FILE}"
    echo -e "${PURPLE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}" | tee -a "${LOG_FILE}"
    echo "" | tee -a "${LOG_FILE}"
}

# ==============================================================================
# BANNER
# ==============================================================================

show_banner() {
    echo ""
    echo -e "${CYAN}"
    cat << 'EOF'
    ╔═══════════════════════════════════════════════════════════════════════════╗
    ║                                                                           ║
    ║   ███╗   ███╗ ██████╗ ██╗███████╗    ███████╗ ██████╗ ██████╗ ████████╗  ║
    ║   ████╗ ████║██╔═══██╗██║██╔════╝    ██╔════╝██╔═══██╗██╔══██╗╚══██╔══╝  ║
    ║   ██╔████╔██║██║   ██║██║█████╗      █████╗  ██║   ██║██████╔╝   ██║     ║
    ║   ██║╚██╔╝██║██║   ██║██║██╔══╝      ██╔══╝  ██║   ██║██╔══██╗   ██║     ║
    ║   ██║ ╚═╝ ██║╚██████╔╝██║███████╗    ██║     ╚██████╔╝██║  ██║   ██║     ║
    ║   ╚═╝     ╚═╝ ╚═════╝ ╚═╝╚══════╝    ╚═╝      ╚═════╝ ╚═╝  ╚═╝   ╚═╝     ║
    ║                                                                           ║
    ║              LORD PROTOCOL v1.0 - FORTRESS DEPLOYMENT                     ║
    ║                                                                           ║
    ╚═══════════════════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}"
}

# ==============================================================================
# PHASE 0: EPISTEMIC RAM-VAULT (Sovereign Manifold Level 7)
# ==============================================================================

init_ram_vault() {
    phase "PHASE 0: EPISTEMIC RAM-VAULT - Secure Volatile Environment"
    
    # Check if RAM-Vault script exists
    if [ -f "${MOIE_ROOT}/scripts/ram_vault.sh" ]; then
        log "🛡️ Initializing Epistemic RAM-Vault..."
        
        # Make executable if needed
        chmod +x "${MOIE_ROOT}/scripts/ram_vault.sh"
        
        # Check if already mounted
        if mount | grep -q "${STEM_ROOT}/PRIVATE_CONTEXT"; then
            log_success "RAM-Vault already mounted"
        else
            # Mount the RAM-Vault (requires admin for hdiutil)
            if bash "${MOIE_ROOT}/scripts/ram_vault.sh" mount >> "${LOG_FILE}" 2>&1; then
                log_success "RAM-Vault mounted (2GB volatile storage)"
            else
                log_warning "RAM-Vault mount failed (may need sudo)"
                # Create fallback directory (non-volatile but still private)
                mkdir -p "${STEM_ROOT}/PRIVATE_CONTEXT"
                chmod 700 "${STEM_ROOT}/PRIVATE_CONTEXT"
                log_warning "Using fallback directory (not volatile)"
            fi
        fi
    else
        log_warning "RAM-Vault script not found, creating structure..."
        mkdir -p "${STEM_ROOT}/PRIVATE_CONTEXT"/{somatic,axioms,kv_cache,logs}
        chmod -R 700 "${STEM_ROOT}/PRIVATE_CONTEXT"
        log_success "Private context directory created (non-volatile)"
    fi
}

# ==============================================================================
# PHASE 1: PREFLIGHT
# ==============================================================================

preflight() {
    phase "PHASE 1: PREFLIGHT CHECKS"
    
    # Check Python
    if command -v python3 &> /dev/null; then
        log_success "Python 3: $(python3 --version)"
    else
        log_error "Python 3 not found"
        exit 1
    fi
    
    # Check XcodeGen
    if command -v xcodegen &> /dev/null; then
        log_success "XcodeGen: $(xcodegen --version)"
    else
        log_warning "XcodeGen not found. Install with: brew install xcodegen"
    fi
    
    # Check memory
    local total_mem=$(sysctl -n hw.memsize 2>/dev/null || echo 0)
    local total_gb=$((total_mem / 1024 / 1024 / 1024))
    log_success "Memory: ${total_gb}GB"
    
    # Check architecture
    local arch=$(uname -m)
    if [ "$arch" = "arm64" ]; then
        log_success "Architecture: Apple Silicon (${arch})"
    else
        log_warning "Architecture: ${arch} (not Apple Silicon)"
    fi
    
    # Check thermal
    local thermal=$(sysctl -n machdep.xcpm.cpu_thermal_level 2>/dev/null || echo "0")
    if [ "$thermal" -ge 2 ]; then
        log_warning "Thermal level: ${thermal}/3 (consider cooling before deployment)"
    else
        log_success "Thermal level: ${thermal}/3"
    fi
}

# ==============================================================================
# PHASE 2: GENESIS
# ==============================================================================

run_genesis() {
    phase "PHASE 2: GENESIS - Crystallizing 12-Layer Ontology"
    
    if [ -f "${SOVEREIGN_ROOT}/genesis/genesis-sequence.sh" ]; then
        bash "${SOVEREIGN_ROOT}/genesis/genesis-sequence.sh" >> "${LOG_FILE}" 2>&1
        log_success "12 layers crystallized"
    else
        log_warning "Genesis script not found, creating structure..."
        mkdir -p "${SOVEREIGN_ROOT}"/{Layer_{01..12}}
        log_success "Structure created"
    fi
    
    # Verify
    local layer_count=$(find "${SOVEREIGN_ROOT}" -maxdepth 1 -type d -name "Layer_*" | wc -l | tr -d ' ')
    log_success "Layers verified: ${layer_count}/12"
}

# ==============================================================================
# PHASE 3: SUBSTRATE
# ==============================================================================

boot_substrate() {
    phase "PHASE 3: SUBSTRATE - Booting Core Systems"
    
    if [ -f "${SOVEREIGN_ROOT}/boot/boot-sovereign.sh" ]; then
        bash "${SOVEREIGN_ROOT}/boot/boot-sovereign.sh" >> "${LOG_FILE}" 2>&1
        log_success "Sovereign boot complete"
    else
        log_warning "Boot script not found"
    fi
    
    # Create cache directories
    mkdir -p "${HOME}/.cache/sovereign"
    mkdir -p "${HOME}/.cache/codebrain"
    mkdir -p "${HOME}/.cache/moie_bridge"
    log_success "Cache directories ready"
}

# ==============================================================================
# PHASE 4: DAEMONS
# ==============================================================================

start_daemons() {
    phase "PHASE 4: DAEMONS - Starting Background Services"
    
    # Immune System
    if [ -f "${SOVEREIGN_ROOT}/immune_system/immune_system.py" ]; then
        if ! pgrep -f "immune_system.py" > /dev/null; then
            nohup python3 "${SOVEREIGN_ROOT}/immune_system/immune_system.py" run \
                > "${LOGS_DIR}/immune_system.log" 2>&1 &
            echo $! > "${PIDS_DIR}/immune_system.pid"
            log_success "Immune System: Started (PID $!)"
        else
            log_success "Immune System: Already running"
        fi
    fi
    
    # Circuit Breaker
    if [ -f "${MOIE_ROOT}/scripts/circuit_breaker.py" ]; then
        if ! pgrep -f "circuit_breaker.py" > /dev/null; then
            nohup python3 "${MOIE_ROOT}/scripts/circuit_breaker.py" \
                > "${LOGS_DIR}/circuit_breaker.log" 2>&1 &
            echo $! > "${PIDS_DIR}/circuit_breaker.pid"
            log_success "Circuit Breaker: Started (PID $!)"
        else
            log_success "Circuit Breaker: Already running"
        fi
    fi
    
    # Model Sentinel
    if [ -f "${MOIE_ROOT}/scripts/model_sentinel.py" ]; then
        if ! pgrep -f "model_sentinel.py" > /dev/null; then
            nohup python3 "${MOIE_ROOT}/scripts/model_sentinel.py" \
                > "${LOGS_DIR}/model_sentinel.log" 2>&1 &
            echo $! > "${PIDS_DIR}/model_sentinel.pid"
            log_success "Model Sentinel: Started (PID $!)"
        else
            log_success "Model Sentinel: Already running"
        fi
    fi
}

# ==============================================================================
# PHASE 5: XCODEGEN
# ==============================================================================

regenerate_project() {
    phase "PHASE 5: XCODEGEN - Regenerating Deterministic Project"
    
    if [ -f "${MOIE_ROOT}/project.yml" ]; then
        if command -v xcodegen &> /dev/null; then
            cd "${MOIE_ROOT}"
            xcodegen generate >> "${LOG_FILE}" 2>&1
            log_success "MoIE.xcodeproj regenerated"
        else
            log_warning "XcodeGen not available"
        fi
    else
        log_warning "project.yml not found"
    fi
}

# ==============================================================================
# PHASE 6: CODEBRAIN
# ==============================================================================

start_codebrain() {
    phase "PHASE 6: CODEBRAIN - Starting AI with TimeWarp"
    
    # Check if already running
    if [ -f "/tmp/codebrain.pid" ]; then
        local pid=$(cat /tmp/codebrain.pid)
        if kill -0 "$pid" 2>/dev/null; then
            log_success "CodeBrain: Already running (PID ${pid})"
            return
        fi
    fi
    
    # Check for model server
    if [ -f "${MOIE_ROOT}/scripts/mlx_model_server.py" ]; then
        log "Starting CodeBrain server..."
        nohup python3 "${MOIE_ROOT}/scripts/mlx_model_server.py" \
            --model mlx-community/Qwen2.5-Coder-7B-Instruct-4bit \
            --port 8080 \
            > "${LOGS_DIR}/codebrain.log" 2>&1 &
        echo $! > /tmp/codebrain.pid
        log_success "CodeBrain: Started (PID $!)"
    else
        log_warning "CodeBrain server script not found"
    fi
}

# ==============================================================================
# PHASE 7: VERIFICATION
# ==============================================================================

verify_deployment() {
    phase "PHASE 7: VERIFICATION"
    
    local services_ok=0
    local services_total=0
    
    # Check Immune System
    ((services_total++))
    if pgrep -f "immune_system.py" > /dev/null; then
        log_success "Immune System: ONLINE"
        ((services_ok++))
    else
        log_error "Immune System: OFFLINE"
    fi
    
    # Check Circuit Breaker
    ((services_total++))
    if pgrep -f "circuit_breaker.py" > /dev/null; then
        log_success "Circuit Breaker: ONLINE"
        ((services_ok++))
    else
        log_warning "Circuit Breaker: OFFLINE"
    fi
    
    # Check CodeBrain
    ((services_total++))
    if [ -f "/tmp/codebrain.pid" ] && kill -0 "$(cat /tmp/codebrain.pid)" 2>/dev/null; then
        log_success "CodeBrain: ONLINE"
        ((services_ok++))
    else
        log_warning "CodeBrain: OFFLINE (may need manual start)"
    fi
    
    # Summary
    echo ""
    log "Services: ${services_ok}/${services_total} online"
}

# ==============================================================================
# PHASE 8: COMPLETE
# ==============================================================================

complete() {
    echo ""
    echo -e "${GREEN}"
    cat << 'EOF'
    ╔═══════════════════════════════════════════════════════════════════════════╗
    ║                                                                           ║
    ║                    🏰 FORTRESS DEPLOYMENT COMPLETE 🏰                     ║
    ║                                                                           ║
    ╠═══════════════════════════════════════════════════════════════════════════╣
    ║                                                                           ║
    ║  The system is now a self-defending development environment:             ║
    ║                                                                           ║
    ║  ✓ 12-Layer Sovereign Stack: Crystallized                                ║
    ║  ✓ Immune System: Monitoring for zombies and runaways                    ║
    ║  ✓ Circuit Breaker: Protecting from memory exhaustion                    ║
    ║  ✓ CodeBrain: AI with TimeWarp persistence                               ║
    ║  ✓ XcodeGen: Deterministic project structure                             ║
    ║                                                                           ║
    ║  LOGS: ~/STEM_SCAFFOLDING/logs/                                          ║
    ║  PIDS: ~/STEM_SCAFFOLDING/pids/                                          ║
    ║                                                                           ║
    ║                         ∞ - 1 = ∞                                        ║
    ║                                                                           ║
    ╚═══════════════════════════════════════════════════════════════════════════╝
EOF
    echo -e "${NC}"
}

# ==============================================================================
# MAIN
# ==============================================================================

main() {
    show_banner
    init_ram_vault
    preflight
    run_genesis
    boot_substrate
    start_daemons
    regenerate_project
    start_codebrain
    verify_deployment
    complete
}

# Handle arguments
case "${1:-}" in
    stop)
        phase "STOPPING ALL SERVICES"
        
        for pidfile in "${PIDS_DIR}"/*.pid; do
            if [ -f "$pidfile" ]; then
                pid=$(cat "$pidfile")
                if kill -0 "$pid" 2>/dev/null; then
                    kill "$pid"
                    log_success "Stopped: $pidfile (PID $pid)"
                fi
                rm -f "$pidfile"
            fi
        done
        
        if [ -f "/tmp/codebrain.pid" ]; then
            pid=$(cat /tmp/codebrain.pid)
            kill "$pid" 2>/dev/null && log_success "CodeBrain stopped"
            rm -f /tmp/codebrain.pid
        fi
        ;;
    status)
        phase "SERVICE STATUS"
        
        for pidfile in "${PIDS_DIR}"/*.pid; do
            if [ -f "$pidfile" ]; then
                pid=$(cat "$pidfile")
                name=$(basename "$pidfile" .pid)
                if kill -0 "$pid" 2>/dev/null; then
                    log_success "${name}: RUNNING (PID $pid)"
                else
                    log_error "${name}: STOPPED"
                fi
            fi
        done
        
        if [ -f "/tmp/codebrain.pid" ]; then
            pid=$(cat /tmp/codebrain.pid)
            if kill -0 "$pid" 2>/dev/null; then
                log_success "codebrain: RUNNING (PID $pid)"
            else
                log_error "codebrain: STOPPED"
            fi
        fi
        ;;
    *)
        main
        ;;
esac
