#!/bin/bash
# Backup Script - Save system state and databases
# Run before major changes or weekly for safety

set -e

BACKUP_DIR="$HOME/sovereign_backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="$BACKUP_DIR/backup_$TIMESTAMP"

echo "════════════════════════════════════════════════════════════════"
echo "  SOVEREIGN SYSTEM BACKUP"
echo "  Creating backup at: $BACKUP_PATH"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Create backup directory
mkdir -p "$BACKUP_PATH"

# Backup databases
echo "[Backup] Databases..."
if [ -d "data" ]; then
    cp -r data "$BACKUP_PATH/"
    echo "  ✓ data/ copied"
fi

# Backup configuration (if exists)
echo "[Backup] Configuration..."
if [ -f ".env" ]; then
    cp .env "$BACKUP_PATH/"
    echo "  ✓ .env copied"
fi

if [ -f "project.yml" ]; then
    cp project.yml "$BACKUP_PATH/"
    echo "  ✓ project.yml copied"
fi

# Backup logs (last 7 days only to save space)
echo "[Backup] Recent logs..."
if [ -d "logs" ]; then
    mkdir -p "$BACKUP_PATH/logs"
    find logs -name "*.log" -mtime -7 -exec cp {} "$BACKUP_PATH/logs/" \;
    echo "  ✓ logs/ (last 7 days) copied"
fi

# Create manifest
echo "[Backup] Creating manifest..."
cat > "$BACKUP_PATH/MANIFEST.txt" << EOF
Sovereign AI Orchestrator Backup
Created: $(date)
Hostname: $(hostname)
User: $USER

Contents:
- data/ (databases and state)
- .env (configuration)
- project.yml (if exists)
- logs/ (last 7 days)

Restore with: ./restore_backup.sh $TIMESTAMP
EOF

# Compress
echo "[Backup] Compressing..."
cd "$BACKUP_DIR"
tar -czf "backup_$TIMESTAMP.tar.gz" "backup_$TIMESTAMP/"
rm -rf "backup_$TIMESTAMP"

BACKUP_SIZE=$(du -h "backup_$TIMESTAMP.tar.gz" | cut -f1)

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  BACKUP COMPLETE"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "  File: $BACKUP_DIR/backup_$TIMESTAMP.tar.gz"
echo "  Size: $BACKUP_SIZE"
echo ""
echo "To restore:"
echo "  ./restore_backup.sh $TIMESTAMP"
echo ""

# Clean old backups (keep last 7)
echo "[Cleanup] Removing old backups (keeping last 7)..."
cd "$BACKUP_DIR"
ls -t backup_*.tar.gz | tail -n +8 | xargs -r rm
echo "  ✓ Old backups cleaned"
echo ""
