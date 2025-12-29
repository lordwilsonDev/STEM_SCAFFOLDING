#!/bin/bash
# ==============================================================================
# Memory Relief Script - Emergency RAM Recovery
# ==============================================================================
# Lord Protocol v1.0
# 
# Use when system enters "Swap-Death Spiral"
# ==============================================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo -e "${RED}🚨 MEMORY RELIEF - Emergency RAM Recovery${NC}"
echo ""

# 1. Report current state
echo "📊 Current memory state:"
vm_stat | head -10
echo ""

# 2. Kill Safari (notorious memory hog)
if pgrep -x "Safari" > /dev/null; then
    echo "🦁 Killing Safari..."
    killall Safari 2>/dev/null || true
fi

# 3. Kill Chrome (even worse)
if pgrep -x "Google Chrome" > /dev/null; then
    echo "🌐 Killing Chrome..."
    killall "Google Chrome" 2>/dev/null || true
fi

# 4. Kill Slack
if pgrep -x "Slack" > /dev/null; then
    echo "💬 Killing Slack..."
    killall Slack 2>/dev/null || true
fi

# 5. Kill Discord
if pgrep -x "Discord" > /dev/null; then
    echo "🎮 Killing Discord..."
    killall Discord 2>/dev/null || true
fi

# 6. Kill Electron apps
pkill -f "Electron" 2>/dev/null || true

# 7. Clear system caches
echo "🧹 Clearing caches..."
rm -rf ~/Library/Caches/* 2>/dev/null || true
rm -rf /tmp/* 2>/dev/null || true

# 8. Purge inactive memory
echo "🧠 Purging inactive memory..."
sudo purge 2>/dev/null || echo "   (requires sudo)"

# 9. Clear font caches
echo "🔤 Clearing font caches..."
sudo atsutil databases -remove 2>/dev/null || true

# 10. Clear Spotlight cache (careful!)
# sudo mdutil -E / 2>/dev/null || true

# 11. Report final state
echo ""
echo "📊 Memory state after relief:"
memory_pressure 2>/dev/null | grep -E "(free percentage|pressure level)" || vm_stat | head -5
echo ""

echo -e "${GREEN}✅ Memory relief complete${NC}"
echo ""
