-- Sovereign Governance Engine - Database Schemas
-- SQLite database for SGE on Mac Mini M1

-- ============================================================================
-- CONSENSUS: Raft Log Storage
-- ============================================================================

CREATE TABLE IF NOT EXISTS raft_logs (
    log_index INTEGER PRIMARY KEY,
    term INTEGER NOT NULL,
    entry_data BLOB NOT NULL,  -- Bincode-serialized Entry<SgeRaftTypeConfig>
    created_at INTEGER NOT NULL  -- Unix timestamp
);

CREATE INDEX idx_raft_term ON raft_logs(term);

-- Raft metadata
CREATE TABLE IF NOT EXISTS raft_state (
    key TEXT PRIMARY KEY,
    value BLOB NOT NULL
);

-- ============================================================================
-- PROVENANCE: Merkle Tree Nodes
-- ============================================================================

CREATE TABLE IF NOT EXISTS merkle_nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    hash BLOB NOT NULL,           -- SHA-256 or BLAKE3 hash (32 bytes)
    parent_id INTEGER,            -- Foreign key to self (NULL for root)
    level INTEGER NOT NULL,       -- 0 for leaves, increasing for branches
    is_leaf BOOLEAN DEFAULT 0,    -- Optimization flag
    data_payload BLOB,            -- Raw transaction data (only for leaves)
    created_at INTEGER NOT NULL,
    
    FOREIGN KEY(parent_id) REFERENCES merkle_nodes(id)
);

CREATE INDEX idx_merkle_parent ON merkle_nodes(parent_id);
CREATE INDEX idx_merkle_level ON merkle_nodes(level);
CREATE INDEX idx_merkle_hash ON merkle_nodes(hash);

-- Merkle roots (checkpoints)
CREATE TABLE IF NOT EXISTS merkle_roots (
    block_height INTEGER PRIMARY KEY,
    root_hash BLOB NOT NULL,
    created_at INTEGER NOT NULL
);

-- ============================================================================
-- REVERSIBILITY: Undo Log
-- ============================================================================

CREATE TABLE IF NOT EXISTS undo_log (
    transaction_id TEXT PRIMARY KEY,
    command_type TEXT NOT NULL,
    reversal_payload TEXT NOT NULL,  -- JSON encoding of inverse command
    expiry_block INTEGER,             -- Block height after which undo expires
    created_at INTEGER NOT NULL
);

CREATE INDEX idx_undo_expiry ON undo_log(expiry_block);

-- ============================================================================
-- COMPLIANCE: Policy Definitions
-- ============================================================================

CREATE TABLE IF NOT EXISTS policies (
    policy_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    description TEXT,
    script_code TEXT NOT NULL,  -- Rhai script or DSL
    active BOOLEAN DEFAULT 1,
    created_at INTEGER NOT NULL,
    updated_at INTEGER NOT NULL
);

-- Policy execution log (compliance receipts)
CREATE TABLE IF NOT EXISTS compliance_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id TEXT NOT NULL,
    policy_id TEXT NOT NULL,
    result TEXT NOT NULL,  -- 'approved' or 'rejected'
    reason TEXT,
    created_at INTEGER NOT NULL,
    
    FOREIGN KEY(policy_id) REFERENCES policies(policy_id)
);

CREATE INDEX idx_compliance_tx ON compliance_log(transaction_id);

-- ============================================================================
-- GAME THEORY: Payoff Matrices & Equilibria
-- ============================================================================

CREATE TABLE IF NOT EXISTS game_matrices (
    proposal_id TEXT PRIMARY KEY,
    matrix_data TEXT NOT NULL,  -- JSON encoding of payoff matrix
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS nash_equilibria (
    proposal_id TEXT NOT NULL,
    equilibrium_data TEXT NOT NULL,  -- JSON array of equilibria
    stability_score REAL NOT NULL,
    created_at INTEGER NOT NULL,
    
    FOREIGN KEY(proposal_id) REFERENCES game_matrices(proposal_id)
);

-- ============================================================================
-- SAFETY: System State
-- ============================================================================

CREATE TABLE IF NOT EXISTS system_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at INTEGER NOT NULL
);

-- Insert initial health status
INSERT OR IGNORE INTO system_state (key, value, updated_at)
VALUES ('health_status', 'nominal', strftime('%s', 'now'));

-- ============================================================================
-- HUMAN CONTROL: Override Log
-- ============================================================================

CREATE TABLE IF NOT EXISTS override_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action_type TEXT NOT NULL,  -- 'pause', 'revert', 'emergency_stop'
    initiator_key TEXT NOT NULL,  -- Public key of sovereign
    reason TEXT,
    created_at INTEGER NOT NULL
);

-- ============================================================================
-- PERFORMANCE OPTIMIZATIONS FOR M1 SSD
-- ============================================================================

-- Enable WAL mode for better concurrent writes
PRAGMA journal_mode = WAL;

-- Optimize cache for M1 SSD speeds
PRAGMA cache_size = -512000;  -- 512MB cache

-- Synchronous mode: NORMAL for performance (safe in WAL mode)
PRAGMA synchronous = NORMAL;

-- Memory-mapped I/O for faster reads
PRAGMA mmap_size = 134217728;  -- 128MB mmap

-- Auto-vacuum for log compaction
PRAGMA auto_vacuum = INCREMENTAL;
