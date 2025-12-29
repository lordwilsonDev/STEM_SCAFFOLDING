#!/bin/bash
# Add Sovereign Command Center aliases to your shell
# Run: source setup_aliases.sh

SOVEREIGN_ROOT="$HOME/STEM_SCAFFOLDING/SOVEREIGN_COMMAND_CENTER"

# Aliases
alias sovereign="python3 $SOVEREIGN_ROOT/scripts/sovereign"
alias sov="python3 $SOVEREIGN_ROOT/scripts/sovereign"
alias sov-start="$SOVEREIGN_ROOT/scripts/launch.sh start"
alias sov-stop="$SOVEREIGN_ROOT/scripts/launch.sh stop"
alias sov-status="python3 $SOVEREIGN_ROOT/scripts/sovereign status"
alias sov-cli="python3 $SOVEREIGN_ROOT/scripts/cli_dashboard.py"
alias sov-logs="tail -f $HOME/STEM_SCAFFOLDING/logs/circuit_breaker.log"

echo "✅ Sovereign aliases loaded!"
echo ""
echo "Available commands:"
echo "  sovereign status    - Show system status"
echo "  sov-start          - Start Command Center"
echo "  sov-stop           - Stop Command Center"
echo "  sov-cli            - Open CLI dashboard"
echo "  sov-logs           - Tail circuit breaker logs"
