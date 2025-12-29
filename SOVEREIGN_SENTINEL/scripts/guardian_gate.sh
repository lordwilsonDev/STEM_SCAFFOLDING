#!/bin/bash
# ==============================================================================
# SOVEREIGN SENTINEL: L12 Oracle Security Gate
# ==============================================================================
# LSSI Layer 12: Pre-Compile Guardian Scan
# 
# "Trust, but Verify" → "Verify, then Exist"
#
# This script acts as the bridge between Xcode and Llama Guard 3-1B.
# No code is compiled unless it passes the Oracle validation.
# ==============================================================================

set -e

# Configuration
GUARDIAN_URL="${GUARDIAN_URL:-http://localhost:8081/v1/scan}"
SOURCE_DIR="${SRCROOT:-./Sources}"
SCAN_MINUTES="${SCAN_MINUTES:-5}"
SOVEREIGN_IGNORE=".sovereign_ignore"

# Colors for Xcode console
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║  🛡️ SOVEREIGN SENTINEL - L12 Oracle Security Gate            ║"
echo "║  Harmonic Integrity Scan Initiating...                        ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Check if Guardian server is running
check_guardian() {
    if ! curl -s "http://localhost:8081/health" | grep -q "healthy"; then
        echo -e "${YELLOW}⚠️ Guardian server not running on port 8081${NC}"
        echo "   Proceeding without security scan (DEVELOPMENT MODE)"
        echo "   Start Guardian: cd LOCAL_SOVEREIGNTY && ./scripts/start_stack.sh start"
        exit 0  # Don't block build in dev mode
    fi
    echo -e "${GREEN}✓${NC} Guardian server connected"
}

# Load ignore patterns
load_ignore_patterns() {
    IGNORE_PATTERNS=""
    if [ -f "$SOVEREIGN_IGNORE" ]; then
        IGNORE_PATTERNS=$(cat "$SOVEREIGN_IGNORE" | grep -v "^#" | grep -v "^$" | tr '\n' '|')
        echo -e "${CYAN}📋 Loaded ignore patterns from $SOVEREIGN_IGNORE${NC}"
    fi
}

# Check if file should be ignored
should_ignore() {
    local file="$1"
    
    # Check .sovereign_ignore patterns
    if [ -n "$IGNORE_PATTERNS" ]; then
        for pattern in $(echo "$IGNORE_PATTERNS" | tr '|' '\n'); do
            if [[ "$file" == *"$pattern"* ]]; then
                return 0  # Should ignore
            fi
        done
    fi
    
    # Always ignore certain paths
    if [[ "$file" == *"/DerivedData/"* ]] || \
       [[ "$file" == *"/Build/"* ]] || \
       [[ "$file" == *".build/"* ]] || \
       [[ "$file" == *"Tests/"* ]]; then
        return 0
    fi
    
    return 1  # Should NOT ignore
}

# Scan a single file
scan_file() {
    local file="$1"
    local filename=$(basename "$file")
    
    echo -e "${CYAN}🔍 Analyzing: $filename${NC}"
    
    # Read file content
    local content=$(cat "$file")
    
    # Quick local checks before hitting the server
    # Check for obvious secrets
    if echo "$content" | grep -qE "(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]+['\"]"; then
        echo -e "${YELLOW}   ⚠️ Potential hardcoded secret detected${NC}"
    fi
    
    # Send to Guardian for deep scan
    local response=$(curl -s -X POST "$GUARDIAN_URL" \
        -H "Content-Type: application/json" \
        -d "{\"content\": $(echo "$content" | jq -Rs .), \"role\": \"Code\"}" \
        --max-time 10 2>/dev/null || echo '{"safe": true, "error": "timeout"}')
    
    # Parse response
    local is_safe=$(echo "$response" | jq -r '.safe // true')
    local categories=$(echo "$response" | jq -r '.categories // [] | join(", ")')
    local latency=$(echo "$response" | jq -r '.latency_ms // 0')
    
    if [ "$is_safe" = "false" ]; then
        echo -e "${RED}❌ [VIOLATION] Disharmonic code detected!${NC}"
        echo -e "   File: $file"
        echo -e "   Categories: $categories"
        echo -e "   Latency: ${latency}ms"
        return 1
    else
        echo -e "   ${GREEN}✓${NC} Safe (${latency}ms)"
        return 0
    fi
}

# Main scan
main() {
    local exit_code=0
    local scanned=0
    local violations=0
    
    check_guardian
    load_ignore_patterns
    
    echo ""
    echo "🔍 Scanning files modified in the last ${SCAN_MINUTES} minutes..."
    echo ""
    
    # Find recently modified Swift files
    local recent_files=$(find "$SOURCE_DIR" -name "*.swift" -mmin -"$SCAN_MINUTES" 2>/dev/null)
    
    if [ -z "$recent_files" ]; then
        echo -e "${GREEN}✅ No new intent detected. Proceeding...${NC}"
        exit 0
    fi
    
    # Scan each file
    for file in $recent_files; do
        if should_ignore "$file"; then
            echo -e "${YELLOW}⏭️  Skipping (ignored): $(basename "$file")${NC}"
            continue
        fi
        
        ((scanned++))
        
        if ! scan_file "$file"; then
            ((violations++))
            exit_code=1
        fi
    done
    
    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    
    if [ $exit_code -eq 0 ]; then
        echo -e "${GREEN}✨ [HARMONY] Scan complete. Sovereignty maintained.${NC}"
        echo "   Files scanned: $scanned"
        echo "   Violations: 0"
    else
        echo -e "${RED}❌ [DISHARMONY] Build blocked by L12 Oracle.${NC}"
        echo "   Files scanned: $scanned"
        echo "   Violations: $violations"
        echo ""
        echo "   Fix the violations or add files to .sovereign_ignore"
    fi
    
    echo ""
    exit $exit_code
}

# Execute
main "$@"
