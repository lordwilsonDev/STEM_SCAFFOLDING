#!/bin/bash
# ==============================================================================
# MoIE FORTRESS - Resource Governor Boot Script
# ==============================================================================
# Lord Protocol v1.0
# 
# Purpose: Manage thermodynamic load on M1 16GB chip
# Pattern: Clean → Generate → Govern → Launch
# 
# Usage:
#   ./boot-fortress.sh          # Full boot
#   ./boot-fortress.sh --quick  # Skip cleanup
#   ./boot-fortress.sh --cold   # Cold start (kill everything)
# ==============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
PROJECT_DIR="$SCRIPT_DIR"
CODEBRAIN_PORT=8080
GUARDIAN_PORT=8081

echo ""
echo -e "${PURPLE}╔══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║  🏰 MoIE FORTRESS - Resource Governor                             ║${NC}"
echo -e "${PURPLE}║  Thermodynamic Load Management for M1 16GB                        ║${NC}"
echo -e "${PURPLE}╚══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# ==============================================================================
# PHASE 0: Memory Status Check
# ==============================================================================
check_memory() {
    echo -e "${CYAN}📊 Checking system memory...${NC}"
    
    # Get memory pressure
    if command -v memory_pressure &> /dev/null; then
        PRESSURE=$(memory_pressure 2>/dev/null | grep "System-wide memory free percentage" | awk '{print $NF}' | tr -d '%')
        
        if [ -n "$PRESSURE" ]; then
            if [ "$PRESSURE" -lt 15 ]; then
                echo -e "${RED}🔴 CRITICAL: Only ${PRESSURE}% memory free!${NC}"
                echo -e "${YELLOW}   Running emergency memory relief...${NC}"
                ./scripts/memory_relief.sh 2>/dev/null || true
            elif [ "$PRESSURE" -lt 30 ]; then
                echo -e "${YELLOW}🟡 WARNING: ${PRESSURE}% memory free${NC}"
            else
                echo -e "${GREEN}🟢 Memory OK: ${PRESSURE}% free${NC}"
            fi
        fi
    fi
    
    # Show top memory consumers
    echo ""
    echo -e "${CYAN}Top memory consumers:${NC}"
    ps -eo pid,rss,comm | sort -k2 -rn | head -5 | awk '{printf "  %s: %.1f GB\n", $3, $2/1024/1024}'
    echo ""
}

# ==============================================================================
# PHASE 1: CLEAN - Kill existing resource hogs
# ==============================================================================
clean_environment() {
    echo -e "${YELLOW}🧹 Phase 1: Clearing memory pressure...${NC}"
    
    # Kill Xcode (gracefully first)
    if pgrep -x "Xcode" > /dev/null; then
        echo "   Closing Xcode..."
        osascript -e 'tell application "Xcode" to quit' 2>/dev/null || true
        sleep 2
        killall Xcode 2>/dev/null || true
    fi
    
    # Kill Simulators
    if pgrep -x "Simulator" > /dev/null; then
        echo "   Closing Simulator..."
        killall Simulator 2>/dev/null || true
    fi
    
    # Kill any orphaned swiftc processes
    pkill -9 -f "swiftc" 2>/dev/null || true
    
    # Clear DerivedData (aggressive)
    if [ "$1" == "--cold" ]; then
        echo "   Clearing DerivedData..."
        rm -rf ~/Library/Developer/Xcode/DerivedData/*
        
        echo "   Clearing module cache..."
        rm -rf ~/Library/Developer/Xcode/DerivedData/ModuleCache.noindex/* 2>/dev/null || true
        rm -rf "$(getconf DARWIN_USER_CACHE_DIR)org.llvm.clang/ModuleCache"/* 2>/dev/null || true
    fi
    
    # Purge inactive memory
    echo "   Purging inactive memory..."
    sudo purge 2>/dev/null || true
    
    echo -e "${GREEN}   ✓ Environment cleaned${NC}"
    echo ""
}

# ==============================================================================
# PHASE 2: GENERATE - Deterministic Project Creation
# ==============================================================================
generate_project() {
    echo -e "${YELLOW}🏗️  Phase 2: Generating Xcode Project...${NC}"
    
    cd "$PROJECT_DIR"
    
    # Validate project.yml first
    echo "   Validating project.yml schema..."
    if ! xcodegen dump --spec project.yml > /dev/null 2>&1; then
        echo -e "${RED}❌ Schema validation FAILED - potential CodeBrain hallucination${NC}"
        echo "   Running schema fix suggestions..."
        
        # Try to auto-fix common issues
        if grep -q "OTHER_LDFLAGS:" project.yml; then
            echo -e "${YELLOW}   ⚠️  Found OTHER_LDFLAGS - should be OTHER_LINKER_FLAGS${NC}"
        fi
        
        exit 1
    fi
    
    # Generate project
    if xcodegen generate --use-cache; then
        echo -e "${GREEN}   ✓ Project generated successfully${NC}"
    else
        echo -e "${RED}❌ XcodeGen FAILED${NC}"
        exit 1
    fi
    
    echo ""
}

# ==============================================================================
# PHASE 3: GOVERN - Start AI Agents with Resource Constraints
# ==============================================================================
govern_ai() {
    echo -e "${YELLOW}🧠 Phase 3: Starting AI stack (throttled)...${NC}"
    
    # Check if CodeBrain already running
    if curl -s "http://127.0.0.1:$CODEBRAIN_PORT/health" 2>/dev/null | grep -q "status"; then
        echo -e "${GREEN}   ✓ CodeBrain already running${NC}"
    else
        # Start CodeBrain with REDUCED priority
        echo "   Starting CodeBrain (nice +10)..."
        
        if [ -f ~/STEM_SCAFFOLDING/LOCAL_SOVEREIGNTY/scripts/start_stack.sh ]; then
            # Use nice to lower priority
            cd ~/STEM_SCAFFOLDING/LOCAL_SOVEREIGNTY
            nice -n 10 ./scripts/start_stack.sh start &
            
            # Wait for startup
            echo "   Waiting for CodeBrain to initialize..."
            for i in {1..30}; do
                if curl -s "http://127.0.0.1:$CODEBRAIN_PORT/health" 2>/dev/null | grep -q "status"; then
                    echo -e "${GREEN}   ✓ CodeBrain ready (throttled priority)${NC}"
                    break
                fi
                sleep 1
                echo -n "."
            done
            echo ""
        else
            echo -e "${YELLOW}   ⚠️  CodeBrain launcher not found${NC}"
        fi
    fi
    
    # Check Guardian
    if curl -s "http://127.0.0.1:$GUARDIAN_PORT/health" 2>/dev/null | grep -q "status"; then
        echo -e "${GREEN}   ✓ Guardian already running${NC}"
    else
        echo -e "${YELLOW}   ⚠️  Guardian not running (security scans disabled)${NC}"
    fi
    
    # Set up ionice for CodeBrain (lower I/O priority)
    CODEBRAIN_PID=$(lsof -ti:$CODEBRAIN_PORT 2>/dev/null | head -1)
    if [ -n "$CODEBRAIN_PID" ]; then
        # On macOS, we can't use ionice, but we can adjust nice
        renice 10 "$CODEBRAIN_PID" 2>/dev/null || true
        echo "   CodeBrain PID $CODEBRAIN_PID renice'd to 10"
    fi
    
    echo ""
}

# ==============================================================================
# PHASE 4: LAUNCH - Open Xcode with optimal settings
# ==============================================================================
launch_xcode() {
    echo -e "${YELLOW}🚀 Phase 4: Launching Xcode...${NC}"
    
    cd "$PROJECT_DIR"
    
    # Disable Xcode indexing temporarily (saves RAM)
    defaults write com.apple.dt.Xcode IDEIndexDisable -bool YES 2>/dev/null || true
    
    # Reduce Xcode's memory footprint
    defaults write com.apple.dt.Xcode ShowBuildOperationDuration -bool NO 2>/dev/null || true
    
    # Open project
    if [ -f "MoIE-Fortress.xcodeproj/project.pbxproj" ]; then
        open "MoIE-Fortress.xcodeproj"
        echo -e "${GREEN}   ✓ Xcode launched${NC}"
    else
        echo -e "${RED}   ✗ Project file not found${NC}"
        exit 1
    fi
    
    # Re-enable indexing after 10 seconds (gives Xcode time to settle)
    (sleep 10 && defaults write com.apple.dt.Xcode IDEIndexDisable -bool NO) &
    
    echo ""
}

# ==============================================================================
# PHASE 5: Monitor - Start background memory watchdog
# ==============================================================================
start_watchdog() {
    echo -e "${YELLOW}👁️  Phase 5: Starting memory watchdog...${NC}"
    
    # Create watchdog script
    cat > /tmp/moie_watchdog.sh << 'WATCHDOG'
#!/bin/bash
while true; do
    # Check memory pressure
    PRESSURE=$(memory_pressure 2>/dev/null | grep "System-wide memory free percentage" | awk '{print $NF}' | tr -d '%')
    
    if [ -n "$PRESSURE" ] && [ "$PRESSURE" -lt 10 ]; then
        # EMERGENCY: Throttle CodeBrain completely
        CODEBRAIN_PID=$(lsof -ti:8080 2>/dev/null | head -1)
        if [ -n "$CODEBRAIN_PID" ]; then
            kill -STOP "$CODEBRAIN_PID" 2>/dev/null
            echo "⚠️ EMERGENCY: CodeBrain STOPPED due to memory pressure"
            
            # Resume after 30 seconds
            sleep 30
            kill -CONT "$CODEBRAIN_PID" 2>/dev/null
            echo "✓ CodeBrain resumed"
        fi
    fi
    
    sleep 5
done
WATCHDOG
    chmod +x /tmp/moie_watchdog.sh
    
    # Kill any existing watchdog
    pkill -f "moie_watchdog" 2>/dev/null || true
    
    # Start new watchdog
    /tmp/moie_watchdog.sh &
    WATCHDOG_PID=$!
    echo "   Watchdog PID: $WATCHDOG_PID"
    echo -e "${GREEN}   ✓ Memory watchdog active${NC}"
    
    echo ""
}

# ==============================================================================
# MAIN
# ==============================================================================

check_memory

case "$1" in
    --quick)
        echo -e "${CYAN}Quick boot (skipping cleanup)...${NC}"
        generate_project
        launch_xcode
        ;;
    --cold)
        echo -e "${CYAN}Cold boot (full cleanup)...${NC}"
        clean_environment --cold
        generate_project
        govern_ai
        launch_xcode
        start_watchdog
        ;;
    *)
        clean_environment
        generate_project
        govern_ai
        launch_xcode
        start_watchdog
        ;;
esac

echo -e "${GREEN}╔══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ✅ FORTRESS READY                                                ║${NC}"
echo -e "${GREEN}║                                                                   ║${NC}"
echo -e "${GREEN}║  CodeBrain: http://127.0.0.1:$CODEBRAIN_PORT (throttled)                    ║${NC}"
echo -e "${GREEN}║  Guardian:  http://127.0.0.1:$GUARDIAN_PORT                               ║${NC}"
echo -e "${GREEN}║  Watchdog:  Active (will throttle AI if memory < 10%)            ║${NC}"
echo -e "${GREEN}║                                                                   ║${NC}"
echo -e "${GREEN}║  Hot Reload: Enabled via Inject                                  ║${NC}"
echo -e "${GREEN}║  Memory Mode: M1 16GB Optimized                                  ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════════╝${NC}"
echo ""
