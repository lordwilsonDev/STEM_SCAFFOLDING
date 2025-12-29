#!/bin/bash
# Restore Script - Restore from backup
# Usage: ./restore_backup.sh TIMESTAMP
# Example: ./restore_backup.sh 20231228_153045

set -e

if [ -z "$1" ]; then
    echo "Usage: ./restore_backup.sh TIMESTAMP"
    echo ""
    echo "Available backups:"
    ls -1 ~/sovereign_backups/backup_*.tar.gz 2>/dev/null | while read file; do
        basename "$file" | sed 's/backup_//g' | sed 's/.tar.gz//g'
    done
    exit 1
fi

TIMESTAMP=$1
BACKUP_DIR="$HOME/sovereign_backups"
BACKUP_FILE="$BACKUP_DIR/backup_$TIMESTAMP.tar.gz"

if [ ! -f "$BACKUP_FILE" ]; then
    echo "❌ Backup not found: $BACKUP_FILE"
    exit 1
fi

echo "════════════════════════════════════════════════════════════════"
echo "  SOVEREIGN SYSTEM RESTORE"
echo "  From: backup_$TIMESTAMP.tar.gz"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Safety check
read -p "This will OVERWRITE current data. Continue? (yes/no): " confirm
if [ "$confirm" != "yes" ]; then
    echo "Restore cancelled."
    exit 0
fi

# Stop running services
echo "[Restore] Stopping services..."
pkill -f "coordinator.py" || true
pkill -f "sovereignty.*monitor" || true

# Create restoration point of current state
echo "[Restore] Creating safety backup of current state..."
if [ -d "data" ]; then
    mv data "data.before_restore.$(date +%s)"
fi

# Extract backup
echo "[Restore] Extracting backup..."
cd "$BACKUP_DIR"
tar -xzf "backup_$TIMESTAMP.tar.gz"

# Restore files
echo "[Restore] Restoring files..."
cd -

if [ -d "$BACKUP_DIR/backup_$TIMESTAMP/data" ]; then
    cp -r "$BACKUP_DIR/backup_$TIMESTAMP/data" .
    echo "  ✓ data/ restored"
fi

if [ -f "$BACKUP_DIR/backup_$TIMESTAMP/.env" ]; then
    cp "$BACKUP_DIR/backup_$TIMESTAMP/.env" .
    echo "  ✓ .env restored"
fi

# Cleanup extraction
rm -rf "$BACKUP_DIR/backup_$TIMESTAMP"

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "  RESTORE COMPLETE"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "  ✓ System restored from backup_$TIMESTAMP"
echo ""
echo "Next steps:"
echo "  1. Run: ./lord_protocol_genesis.sh"
echo "  2. Run: ./sovereignty analyze"
echo "  3. Verify system is healthy"
echo ""
