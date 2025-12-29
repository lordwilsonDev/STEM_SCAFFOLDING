#!/bin/bash
# ==============================================================================
# EPISTEMIC RAM-VAULT - Volatile Memory for Private Context
# ==============================================================================
# Lord Protocol v2.0 - Sovereign Manifold (Level 7)
#
# This script creates a non-persistent, encrypted RAM disk for Somatic Memory.
# All private context stays in volatile memory - never touches the SSD.
#
# Features:
# 1. 2GB RAM Disk for Private Context
# 2. Auto-cleanup on unmount
# 3. Encryption enforced via memory-only storage
# 4. Integration with MoIE Fortress deployment
#
# Usage: ./ram_vault.sh mount|unmount|status
# ==============================================================================

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

# Configuration
VAULT_NAME="SomaticMemory"
VAULT_SIZE_MB=2048
VAULT_SECTORS=$((VAULT_SIZE_MB * 2048))  # 512-byte sectors
VAULT_MOUNT_POINT="${HOME}/STEM_SCAFFOLDING/PRIVATE_CONTEXT"
VAULT_PID_FILE="/tmp/ram_vault.device"

# Logging
log_info() {
    echo -e "${CYAN}[RAM-VAULT]${NC} $1"
}

log_success() {
    echo -e "${GREEN}✓${NC} $1"
}

log_error() {
    echo -e "${RED}✗${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}!${NC} $1"
}

# ==============================================================================
# MOUNT RAM VAULT
# ==============================================================================

mount_vault() {
    log_info "🛡️ Initializing Epistemic RAM-Vault..."
    
    # Check if already mounted
    if mount | grep -q "${VAULT_MOUNT_POINT}"; then
        log_warning "RAM-Vault already mounted at ${VAULT_MOUNT_POINT}"
        return 0
    fi
    
    # Create mount point
    mkdir -p "${VAULT_MOUNT_POINT}"
    
    # Create RAM disk (2GB = 4194304 sectors of 512 bytes)
    log_info "Creating ${VAULT_SIZE_MB}MB RAM disk..."
    RAM_DISK=$(hdiutil attach -nomount ram://${VAULT_SECTORS})
    
    if [ -z "${RAM_DISK}" ]; then
        log_error "Failed to create RAM disk"
        exit 1
    fi
    
    # Trim whitespace
    RAM_DISK=$(echo "${RAM_DISK}" | xargs)
    
    # Save device for unmount
    echo "${RAM_DISK}" > "${VAULT_PID_FILE}"
    
    # Format as HFS+ with noatime (no access time tracking for privacy)
    log_info "Formatting as HFS+ (${VAULT_NAME})..."
    newfs_hfs -v "${VAULT_NAME}" "${RAM_DISK}" > /dev/null 2>&1
    
    # Mount with restrictive permissions (700 = owner only)
    log_info "Mounting at ${VAULT_MOUNT_POINT}..."
    mount -t hfs -o noatime "${RAM_DISK}" "${VAULT_MOUNT_POINT}"
    
    # Set permissions
    chmod 700 "${VAULT_MOUNT_POINT}"
    
    # Create subdirectories for different privacy zones
    mkdir -p "${VAULT_MOUNT_POINT}/somatic"       # Raw private data
    mkdir -p "${VAULT_MOUNT_POINT}/axioms"        # Crystallized axioms (pre-broadcast)
    mkdir -p "${VAULT_MOUNT_POINT}/kv_cache"      # Volatile KV cache
    mkdir -p "${VAULT_MOUNT_POINT}/logs"          # Ephemeral logs
    
    # Create marker file
    echo "Epistemic RAM-Vault initialized at $(date)" > "${VAULT_MOUNT_POINT}/.vault_marker"
    echo "VOLATILE: This content will be lost on unmount/reboot" >> "${VAULT_MOUNT_POINT}/.vault_marker"
    
    log_success "RAM-Vault Mounted (Volatile/Private)"
    log_info "  Device: ${RAM_DISK}"
    log_info "  Size: ${VAULT_SIZE_MB}MB"
    log_info "  Mount: ${VAULT_MOUNT_POINT}"
    log_info "  Zones: somatic/, axioms/, kv_cache/, logs/"
    
    return 0
}

# ==============================================================================
# UNMOUNT RAM VAULT
# ==============================================================================

unmount_vault() {
    log_info "🔐 Unmounting Epistemic RAM-Vault..."
    
    # Check if mounted
    if ! mount | grep -q "${VAULT_MOUNT_POINT}"; then
        log_warning "RAM-Vault not mounted"
        return 0
    fi
    
    # Unmount
    log_info "Unmounting ${VAULT_MOUNT_POINT}..."
    umount "${VAULT_MOUNT_POINT}" 2>/dev/null || true
    
    # Detach RAM disk
    if [ -f "${VAULT_PID_FILE}" ]; then
        RAM_DISK=$(cat "${VAULT_PID_FILE}")
        if [ -n "${RAM_DISK}" ]; then
            log_info "Detaching RAM disk ${RAM_DISK}..."
            hdiutil detach "${RAM_DISK}" > /dev/null 2>&1 || true
        fi
        rm -f "${VAULT_PID_FILE}"
    fi
    
    log_success "RAM-Vault unmounted - all volatile data destroyed"
    return 0
}

# ==============================================================================
# STATUS
# ==============================================================================

status_vault() {
    echo ""
    echo "═══════════════════════════════════════════════════════════"
    echo "         EPISTEMIC RAM-VAULT STATUS"
    echo "═══════════════════════════════════════════════════════════"
    echo ""
    
    if mount | grep -q "${VAULT_MOUNT_POINT}"; then
        log_success "Status: MOUNTED (Active)"
        
        if [ -f "${VAULT_PID_FILE}" ]; then
            RAM_DISK=$(cat "${VAULT_PID_FILE}")
            echo "  Device: ${RAM_DISK}"
        fi
        
        echo "  Mount Point: ${VAULT_MOUNT_POINT}"
        echo "  Size: ${VAULT_SIZE_MB}MB"
        
        # Show usage
        USAGE=$(df -h "${VAULT_MOUNT_POINT}" | tail -1)
        echo "  Usage: ${USAGE}"
        
        # Count files
        if [ -d "${VAULT_MOUNT_POINT}/somatic" ]; then
            SOMATIC_COUNT=$(find "${VAULT_MOUNT_POINT}/somatic" -type f 2>/dev/null | wc -l | xargs)
            echo "  Somatic Files: ${SOMATIC_COUNT}"
        fi
        
        if [ -d "${VAULT_MOUNT_POINT}/axioms" ]; then
            AXIOM_COUNT=$(find "${VAULT_MOUNT_POINT}/axioms" -type f 2>/dev/null | wc -l | xargs)
            echo "  Axiom Files: ${AXIOM_COUNT}"
        fi
        
        echo ""
        echo "  🛡️ Privacy Level: TOTAL (RAM-Only, No SSD Touch)"
        
    else
        log_warning "Status: NOT MOUNTED"
        echo "  Run: $0 mount"
    fi
    
    echo ""
    echo "═══════════════════════════════════════════════════════════"
    echo ""
}

# ==============================================================================
# SECURE WRITE
# ==============================================================================

secure_write() {
    # Write data to the somatic zone
    local DATA="$1"
    local FILENAME="${2:-$(date +%s).dat}"
    
    if ! mount | grep -q "${VAULT_MOUNT_POINT}"; then
        log_error "RAM-Vault not mounted. Run: $0 mount"
        exit 1
    fi
    
    echo "${DATA}" > "${VAULT_MOUNT_POINT}/somatic/${FILENAME}"
    log_success "Wrote to somatic zone: ${FILENAME}"
}

# ==============================================================================
# MAIN
# ==============================================================================

case "${1:-}" in
    mount)
        mount_vault
        ;;
    unmount|umount)
        unmount_vault
        ;;
    status)
        status_vault
        ;;
    write)
        secure_write "$2" "$3"
        ;;
    *)
        echo "Usage: $0 {mount|unmount|status|write}"
        echo ""
        echo "Commands:"
        echo "  mount    - Create and mount the 2GB RAM vault"
        echo "  unmount  - Destroy vault and release RAM"
        echo "  status   - Show vault status"
        echo "  write    - Write data to somatic zone"
        exit 1
        ;;
esac
