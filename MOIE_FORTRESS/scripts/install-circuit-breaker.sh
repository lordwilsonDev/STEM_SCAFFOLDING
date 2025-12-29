#!/bin/bash
# ==============================================================================
# ENERGY CIRCUIT BREAKER - Installation Script
# ==============================================================================
# Lord Protocol v1.0
#
# Installs and configures the complete Energy Circuit Breaker system:
# 1. Circuit Breaker Daemon (user-space)
# 2. Thermal Sensor Proxy (root, optional)
# 3. MLX Server Wrapper
# 4. All necessary directories and permissions
#
# ==============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

echo ""
echo -e "${PURPLE}╔══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${PURPLE}║  ⚡ ENERGY CIRCUIT BREAKER - Installation                        ║${NC}"
echo -e "${PURPLE}║  Lord Protocol v1.0                                              ║${NC}"
echo -e "${PURPLE}╚══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# =============================================================================
# 1. CREATE DIRECTORIES
# =============================================================================

echo -e "${BLUE}📁 Creating directories...${NC}"

mkdir -p ~/.cache/energy_breaker
mkdir -p ~/.cache/codebrain
mkdir -p ~/Library/LaunchAgents

echo -e "${GREEN}   ✓ Directories created${NC}"

# =============================================================================
# 2. MAKE SCRIPTS EXECUTABLE
# =============================================================================

echo -e "${BLUE}🔧 Setting permissions...${NC}"

chmod +x "$PROJECT_DIR/scripts/circuit_breaker.py"
chmod +x "$PROJECT_DIR/scripts/mlx_server_wrapper.py"
chmod +x "$PROJECT_DIR/scripts/energy_sensor_proxy.sh"
chmod +x "$PROJECT_DIR/scripts/boot-fortress.sh"
chmod +x "$PROJECT_DIR/scripts/memory_relief.sh"

echo -e "${GREEN}   ✓ Scripts are executable${NC}"

# =============================================================================
# 3. INSTALL CIRCUIT BREAKER LAUNCHAGENT
# =============================================================================

echo -e "${BLUE}🚀 Installing Circuit Breaker daemon...${NC}"

# Update the plist with the correct path
PLIST_SRC="$PROJECT_DIR/launchd/com.sovereign.energybreaker.plist"
PLIST_DST=~/Library/LaunchAgents/com.sovereign.energybreaker.plist

if [ -f "$PLIST_SRC" ]; then
    # Unload if already loaded
    launchctl unload "$PLIST_DST" 2>/dev/null || true
    
    # Copy plist
    cp "$PLIST_SRC" "$PLIST_DST"
    
    # Update paths in plist to current user
    sed -i '' "s|/Users/lordwilson|$HOME|g" "$PLIST_DST"
    
    # Load the agent
    launchctl load "$PLIST_DST"
    
    echo -e "${GREEN}   ✓ Circuit Breaker daemon installed and running${NC}"
else
    echo -e "${YELLOW}   ⚠️  LaunchAgent plist not found${NC}"
fi

# =============================================================================
# 4. OPTIONAL: INSTALL THERMAL SENSOR PROXY (REQUIRES SUDO)
# =============================================================================

echo ""
echo -e "${YELLOW}The thermal sensor proxy requires root privileges to access powermetrics.${NC}"
echo -e "${YELLOW}Without it, the Circuit Breaker will use memory pressure only.${NC}"
echo ""
read -p "Install thermal sensor proxy? (requires sudo) [y/N]: " install_sensor

if [ "$install_sensor" = "y" ] || [ "$install_sensor" = "Y" ]; then
    echo -e "${BLUE}🌡️  Installing Thermal Sensor Proxy...${NC}"
    
    SENSOR_PLIST_SRC="$PROJECT_DIR/launchd/com.sovereign.energysensor.plist"
    SENSOR_PLIST_DST="/Library/LaunchDaemons/com.sovereign.energysensor.plist"
    
    # Update paths
    TMP_PLIST="/tmp/com.sovereign.energysensor.plist"
    cp "$SENSOR_PLIST_SRC" "$TMP_PLIST"
    sed -i '' "s|/Users/lordwilson|$HOME|g" "$TMP_PLIST"
    
    # Install with sudo
    sudo cp "$TMP_PLIST" "$SENSOR_PLIST_DST"
    sudo chown root:wheel "$SENSOR_PLIST_DST"
    sudo launchctl load "$SENSOR_PLIST_DST"
    
    rm "$TMP_PLIST"
    
    echo -e "${GREEN}   ✓ Thermal sensor proxy installed${NC}"
else
    echo -e "${YELLOW}   Skipping thermal sensor proxy${NC}"
fi

# =============================================================================
# 5. INSTALL PYTHON DEPENDENCIES
# =============================================================================

echo ""
echo -e "${BLUE}🐍 Checking Python dependencies...${NC}"

# Check for pip
if command -v pip3 &> /dev/null; then
    # Install psutil if needed (used by circuit_breaker.py)
    pip3 install psutil --quiet 2>/dev/null && echo -e "${GREEN}   ✓ psutil installed${NC}" || true
    
    # Flask for MLX server (optional)
    pip3 install flask --quiet 2>/dev/null && echo -e "${GREEN}   ✓ flask installed${NC}" || true
else
    echo -e "${YELLOW}   ⚠️  pip3 not found - install dependencies manually${NC}"
fi

# =============================================================================
# 6. CREATE CONVENIENCE ALIASES
# =============================================================================

echo ""
echo -e "${BLUE}📝 Creating convenience commands...${NC}"

# Create a bin directory and add commands
mkdir -p ~/.local/bin

# Circuit breaker control script
cat > ~/.local/bin/breaker << 'EOF'
#!/bin/bash
case "$1" in
    status)
        if pgrep -f "circuit_breaker.py" > /dev/null; then
            echo "⚡ Circuit Breaker: ACTIVE"
            cat ~/.cache/energy_breaker/daemon_state.json 2>/dev/null | python3 -m json.tool || echo "No state file"
        else
            echo "⚡ Circuit Breaker: INACTIVE"
        fi
        ;;
    start)
        launchctl load ~/Library/LaunchAgents/com.sovereign.energybreaker.plist
        echo "⚡ Circuit Breaker started"
        ;;
    stop)
        launchctl unload ~/Library/LaunchAgents/com.sovereign.energybreaker.plist
        echo "⚡ Circuit Breaker stopped"
        ;;
    logs)
        tail -f ~/.cache/energy_breaker/daemon.log
        ;;
    *)
        echo "Usage: breaker {status|start|stop|logs}"
        ;;
esac
EOF
chmod +x ~/.local/bin/breaker

# CodeBrain control script
cat > ~/.local/bin/codebrain << 'EOF'
#!/bin/bash
case "$1" in
    start)
        cd ~/STEM_SCAFFOLDING/MOIE_FORTRESS
        nohup python3 scripts/mlx_server_wrapper.py > /dev/null 2>&1 &
        echo "🧠 CodeBrain starting..."
        sleep 2
        if curl -s http://127.0.0.1:8080/health | grep -q "healthy"; then
            echo "🧠 CodeBrain: READY"
        else
            echo "🧠 CodeBrain: Starting (check logs)"
        fi
        ;;
    stop)
        if [ -f /tmp/codebrain.pid ]; then
            kill $(cat /tmp/codebrain.pid) 2>/dev/null
            echo "🧠 CodeBrain stopped"
        else
            pkill -f "mlx_server_wrapper" 2>/dev/null
            echo "🧠 CodeBrain stopped"
        fi
        ;;
    hibernate)
        if [ -f /tmp/codebrain.pid ]; then
            kill -SIGUSR1 $(cat /tmp/codebrain.pid)
            echo "🧠 CodeBrain hibernating (state saved)..."
        else
            echo "🧠 CodeBrain not running"
        fi
        ;;
    status)
        if curl -s http://127.0.0.1:8080/health | grep -q "healthy"; then
            echo "🧠 CodeBrain: RUNNING"
            curl -s http://127.0.0.1:8080/health | python3 -m json.tool
        else
            echo "🧠 CodeBrain: OFFLINE"
        fi
        ;;
    *)
        echo "Usage: codebrain {start|stop|hibernate|status}"
        ;;
esac
EOF
chmod +x ~/.local/bin/codebrain

echo -e "${GREEN}   ✓ Commands installed: breaker, codebrain${NC}"

# =============================================================================
# 7. VERIFY INSTALLATION
# =============================================================================

echo ""
echo -e "${BLUE}🔍 Verifying installation...${NC}"

# Check Circuit Breaker
sleep 2
if pgrep -f "circuit_breaker.py" > /dev/null; then
    echo -e "${GREEN}   ✓ Circuit Breaker daemon is running${NC}"
else
    echo -e "${YELLOW}   ⚠️  Circuit Breaker daemon not started (check logs)${NC}"
fi

# Check thermal sensor (if installed)
if [ -f /Library/LaunchDaemons/com.sovereign.energysensor.plist ]; then
    if [ -f /tmp/energy_breaker_thermal_signal ]; then
        THERMAL=$(cat /tmp/energy_breaker_thermal_signal)
        echo -e "${GREEN}   ✓ Thermal sensor active: $THERMAL${NC}"
    else
        echo -e "${YELLOW}   ⚠️  Waiting for thermal data...${NC}"
    fi
fi

# =============================================================================
# DONE
# =============================================================================

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ✅ INSTALLATION COMPLETE                                        ║${NC}"
echo -e "${GREEN}║                                                                   ║${NC}"
echo -e "${GREEN}║  Commands:                                                        ║${NC}"
echo -e "${GREEN}║    breaker status   - Check Circuit Breaker status               ║${NC}"
echo -e "${GREEN}║    breaker logs     - View real-time logs                        ║${NC}"
echo -e "${GREEN}║    codebrain start  - Start CodeBrain server                     ║${NC}"
echo -e "${GREEN}║    codebrain hibernate - Save state and stop                     ║${NC}"
echo -e "${GREEN}║                                                                   ║${NC}"
echo -e "${GREEN}║  Add to PATH: export PATH=\"\$HOME/.local/bin:\$PATH\"              ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════════╝${NC}"
echo ""
