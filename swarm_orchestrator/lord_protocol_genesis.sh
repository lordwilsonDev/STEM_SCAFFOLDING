#!/bin/bash
# LORD PROTOCOL GENESIS SCRIPT
# Mac Mini M1 (16GB) - Complete deterministic clean state
# Execute before critical deployments or when system behavior is suspect

set -e  # Exit on any error

echo "════════════════════════════════════════════════════════════════════════════════"
echo "  LORD PROTOCOL v1.0 - GENESIS SEQUENCE"
echo "  Target: Mac Mini M1 Sovereign AI Orchestrator"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Base directory
SWARM_DIR="/Users/lordwilson/STEM_SCAFFOLDING/swarm_orchestrator"
cd "$SWARM_DIR"

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 1: PROCESS TERMINATION
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 1] Process Termination..."

# Kill all Python worker processes
pkill -f "python.*worker" || echo "  No worker processes found"

# Kill coordinator if running
pkill -f "coordinator.py" || echo "  No coordinator found"

# Kill monitoring daemon
pkill -f "sovereignty.*monitor" || echo "  No monitor daemon found"

# Kill asitop collector
pkill -f "lssi_metrics_collector" || echo "  No metrics collector found"

sleep 2  # Allow processes to fully terminate

echo -e "${GREEN}✓${NC} Process cleanup complete"
echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 2: STATE DATABASE INTEGRITY
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 2] State Database Integrity..."

# Create data directory if missing
mkdir -p "$SWARM_DIR/data"

# State database
STATE_DB="$SWARM_DIR/data/swarm_state.db"
if [ -f "$STATE_DB" ]; then
    echo "  Backing up state database..."
    BACKUP_FILE="$STATE_DB.backup.$(date +%s)"
    cp "$STATE_DB" "$BACKUP_FILE"
    echo "  Backup: $BACKUP_FILE"
    
    echo "  Running VACUUM (reclaim space)..."
    sqlite3 "$STATE_DB" "VACUUM;" 2>/dev/null || echo -e "${YELLOW}⚠${NC} VACUUM failed"
    
    echo "  Running integrity check..."
    INTEGRITY=$(sqlite3 "$STATE_DB" "PRAGMA integrity_check;" 2>/dev/null)
    if [ "$INTEGRITY" = "ok" ]; then
        echo -e "${GREEN}✓${NC} State DB integrity: OK"
    else
        echo -e "${RED}✗${NC} State DB corrupted: $INTEGRITY"
        echo "  Moving corrupted DB to $STATE_DB.corrupted"
        mv "$STATE_DB" "$STATE_DB.corrupted"
    fi
    
    echo "  Resetting orphaned tasks..."
    sqlite3 "$STATE_DB" "UPDATE tasks SET status='PENDING' WHERE status='RUNNING';" 2>/dev/null || true
else
    echo "  No state database found (will be created on first run)"
fi

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 3: METRICS DATABASE INTEGRITY
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 3] Metrics Database Integrity..."

METRICS_DB="$SWARM_DIR/data/lssi_metrics.db"
if [ -f "$METRICS_DB" ]; then
    echo "  Checking metrics database..."
    METRICS_INTEGRITY=$(sqlite3 "$METRICS_DB" "PRAGMA integrity_check;" 2>/dev/null)
    if [ "$METRICS_INTEGRITY" = "ok" ]; then
        echo -e "${GREEN}✓${NC} Metrics DB integrity: OK"
        
        # Get record count
        RECORD_COUNT=$(sqlite3 "$METRICS_DB" "SELECT COUNT(*) FROM layer4_thermal;" 2>/dev/null || echo "0")
        echo "  Records in layer4_thermal: $RECORD_COUNT"
        
        # Vacuum if > 10000 records
        if [ "$RECORD_COUNT" -gt 10000 ]; then
            echo "  Running VACUUM (large dataset)..."
            sqlite3 "$METRICS_DB" "VACUUM;"
        fi
    else
        echo -e "${RED}✗${NC} Metrics DB corrupted, reinitializing..."
        rm "$METRICS_DB"
    fi
else
    echo "  No metrics database found (will be created on first run)"
fi

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 4: MEMORY & THERMAL CHECK (M1 Specific)
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 4] Hardware Health Check..."

# Total memory
TOTAL_GB=$(sysctl -n hw.memsize | awk '{printf "%.1f", $1/1024/1024/1024}')
echo "  Total Memory: ${TOTAL_GB}GB"

# Available memory (rough estimate)
FREE_GB=$(vm_stat | grep "Pages free" | awk '{printf "%.1f", $3 * 4096 / 1024 / 1024 / 1024}')
echo "  Free Memory: ${FREE_GB}GB"

# Memory pressure
MEMORY_PRESSURE=$(memory_pressure 2>/dev/null | head -1 || echo "unknown")
echo "  Memory Pressure: $MEMORY_PRESSURE"

if (( $(echo "$FREE_GB < 4.0" | bc -l 2>/dev/null || echo 0) )); then
    echo -e "${YELLOW}⚠${NC} WARNING: Low available memory. Consider reboot or closing apps."
fi

# CPU temperature (if powermetrics available)
if command -v powermetrics &> /dev/null; then
    echo "  Checking CPU temperature..."
    # This requires sudo, so may fail
    CPU_TEMP=$(sudo -n timeout 2 powermetrics -n 1 -i 1000 --samplers cpu_power 2>/dev/null | grep "CPU die temperature" | awk '{print $4}' || echo "N/A")
    echo "  CPU Temperature: ${CPU_TEMP}°C"
fi

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 5: ASITOP DAEMON VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 5] asitop Integration Check..."

if [ -d "$SWARM_DIR/asitop" ]; then
    echo -e "${GREEN}✓${NC} asitop repository found"
    
    # Check if daemon is configured
    DAEMON_PLIST="$HOME/Library/LaunchAgents/com.sovereign.asitop.plist"
    if [ -f "$DAEMON_PLIST" ]; then
        echo -e "${GREEN}✓${NC} asitop daemon configured"
        
        # Check if loaded
        if launchctl list | grep -q "com.sovereign.asitop"; then
            echo -e "${GREEN}✓${NC} asitop daemon running"
        else
            echo -e "${YELLOW}⚠${NC} asitop daemon not running (metrics will be estimated)"
            echo "  To start: launchctl load $DAEMON_PLIST"
        fi
    else
        echo -e "${YELLOW}⚠${NC} asitop daemon not configured (run ./deploy_asitop.sh)"
    fi
else
    echo -e "${YELLOW}⚠${NC} asitop not installed (metrics will be estimated)"
    echo "  To install: ./deploy_asitop.sh"
fi

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 6: DEPENDENCY VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 6] Dependency Verification..."

source "$SWARM_DIR/venv/bin/activate" 2>/dev/null || {
    echo -e "${RED}✗${NC} Virtual environment not found!"
    echo "  Create with: python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt"
    exit 1
}

echo "  Checking critical imports..."

python3 -c "import psutil" 2>/dev/null && echo -e "${GREEN}✓${NC} psutil" || echo -e "${RED}✗${NC} psutil (pip install psutil)"
python3 -c "import asyncio" 2>/dev/null && echo -e "${GREEN}✓${NC} asyncio" || echo -e "${RED}✗${NC} asyncio"
python3 -c "import sqlite3" 2>/dev/null && echo -e "${GREEN}✓${NC} sqlite3" || echo -e "${RED}✗${NC} sqlite3"
python3 -c "from src.worker_pool import WorkerPool" 2>/dev/null && echo -e "${GREEN}✓${NC} worker_pool" || echo -e "${RED}✗${NC} worker_pool"
python3 -c "from src.telemetry_sovereignty_v2 import TelemetrySovereignty" 2>/dev/null && echo -e "${GREEN}✓${NC} telemetry_sovereignty_v2" || echo -e "${RED}✗${NC} telemetry_sovereignty_v2"

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 7: LOG ROTATION
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 7] Log Management..."

mkdir -p "$SWARM_DIR/logs"

# Rotate logs if > 10MB
for logfile in "$SWARM_DIR/logs"/*.log; do
    if [ -f "$logfile" ]; then
        SIZE=$(stat -f%z "$logfile" 2>/dev/null || echo "0")
        if [ "$SIZE" -gt 10485760 ]; then  # 10MB
            echo "  Rotating large log: $(basename $logfile)"
            mv "$logfile" "$logfile.$(date +%s)"
            gzip "$logfile.$(date +%s)" &
        fi
    fi
done

echo -e "${GREEN}✓${NC} Log rotation complete"
echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 8: SOVEREIGNTY BASELINE
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 8] Sovereignty Baseline Assessment..."

if [ -x "$SWARM_DIR/sovereignty" ]; then
    echo "  Running sovereignty analysis..."
    BASELINE_REPORT=$("$SWARM_DIR/sovereignty" analyze 2>/dev/null || echo "FAILED")
    
    if echo "$BASELINE_REPORT" | grep -q "TOTAL SOVEREIGNTY SCORE"; then
        BASELINE_SCORE=$(echo "$BASELINE_REPORT" | grep "TOTAL SOVEREIGNTY SCORE" | awk '{print $4}' | cut -d'/' -f1)
        echo -e "  Baseline Sovereignty Score: ${GREEN}$BASELINE_SCORE${NC}/10.0"
        
        # Save baseline
        echo "$BASELINE_REPORT" > "$SWARM_DIR/data/genesis_baseline.$(date +%s).txt"
        
        # Check if production-ready
        if (( $(echo "$BASELINE_SCORE < 8.0" | bc -l) )); then
            echo -e "${YELLOW}⚠${NC} WARNING: Baseline score < 8.0. System not production-ready."
            echo "  Run: ./sovereignty roadmap --target-score 9.6"
        elif (( $(echo "$BASELINE_SCORE >= 9.0" | bc -l) )); then
            echo -e "${GREEN}✓${NC} System is production-ready (score >= 9.0)"
        else
            echo -e "${GREEN}✓${NC} System is staging-ready (score >= 8.0)"
        fi
    else
        echo -e "${YELLOW}⚠${NC} Sovereignty analysis failed (check dependencies)"
    fi
else
    echo -e "${YELLOW}⚠${NC} Sovereignty CLI not found (./sovereignty)"
fi

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# PHASE 9: DISK SPACE CHECK
# ═══════════════════════════════════════════════════════════════════════════════
echo "[Genesis Phase 9] Disk Space Verification..."

AVAILABLE_GB=$(df -H "$SWARM_DIR" | tail -1 | awk '{print $4}' | sed 's/G//')
echo "  Available disk space: ${AVAILABLE_GB}GB"

if (( $(echo "$AVAILABLE_GB < 10" | bc -l 2>/dev/null || echo 0) )); then
    echo -e "${RED}✗${NC} CRITICAL: Less than 10GB free. Clean up disk space!"
elif (( $(echo "$AVAILABLE_GB < 50" | bc -l 2>/dev/null || echo 0) )); then
    echo -e "${YELLOW}⚠${NC} WARNING: Less than 50GB free. Monitor disk usage."
else
    echo -e "${GREEN}✓${NC} Adequate disk space available"
fi

echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# GENESIS COMPLETE
# ═══════════════════════════════════════════════════════════════════════════════
echo "════════════════════════════════════════════════════════════════════════════════"
echo "  GENESIS SEQUENCE COMPLETE"
echo "════════════════════════════════════════════════════════════════════════════════"
echo ""
echo "System Status: READY FOR COLD BOOT"
echo ""
echo "Next Steps:"
echo "  1. Start monitoring:    ./sovereignty monitor --interval 30"
echo "  2. Run validation:      python demo_sovereignty.py"
echo "  3. Deploy workers:      python -m src.coordinator"
echo ""
echo "Optional (Production):"
echo "  - Enable asitop daemon: launchctl load ~/Library/LaunchAgents/com.sovereign.asitop.plist"
echo "  - Schedule daily genesis: Add to cron or LaunchDaemon"
echo ""
echo "════════════════════════════════════════════════════════════════════════════════"
