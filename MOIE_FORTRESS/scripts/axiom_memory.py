#!/usr/bin/env python3
"""
==============================================================================
AXIOM MEMORY - Swarm State Persistence & Integrity
==============================================================================
Lord Protocol v2.0 - SRE Final Mile

The Axiom Memory prevents "Queue Drift" by maintaining a ledger of swarm state
before and after restarts. This ensures:

1. No Silent Task Loss - Tasks don't disappear during restarts
2. State Continuity - Swarm wakes up with correct context
3. Integrity Verification - Post-restart queue matches pre-restart

Storage: PRIVATE_CONTEXT (RAM-Vault when available, fallback to disk)

==============================================================================
"""

import json
import time
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from datetime import datetime

# =============================================================================
# CONFIGURATION
# =============================================================================

# Primary: RAM-Vault (volatile, private)
PRIVATE_CONTEXT = Path.home() / "STEM_SCAFFOLDING" / "PRIVATE_CONTEXT"

# Fallback: Persistent storage (if RAM-Vault not mounted)
FALLBACK_STORAGE = Path.home() / ".cache" / "moie_axiom_memory"

def get_storage_path() -> Path:
    """Get the best available storage path for axiom memory."""
    if PRIVATE_CONTEXT.exists() and PRIVATE_CONTEXT.is_dir():
        return PRIVATE_CONTEXT / "swarm_state.jsonl"
    else:
        FALLBACK_STORAGE.mkdir(parents=True, exist_ok=True)
        return FALLBACK_STORAGE / "swarm_state.jsonl"

# =============================================================================
# DATA TYPES
# =============================================================================

@dataclass
class SwarmCheckpoint:
    """A point-in-time snapshot of swarm state."""
    timestamp: float
    timestamp_iso: str
    queue_pending: int
    queue_running: int
    queue_completed: int
    queue_failed: int
    active_workers: int
    checkpoint_type: str  # "pre_shutdown", "post_startup", "periodic"
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict:
        d = asdict(self)
        if d['metadata'] is None:
            d['metadata'] = {}
        return d
    
    @classmethod
    def from_dict(cls, d: Dict) -> 'SwarmCheckpoint':
        return cls(**d)

@dataclass
class IntegrityReport:
    """Result of integrity verification."""
    is_valid: bool
    pre_checkpoint: Optional[SwarmCheckpoint]
    post_checkpoint: Optional[SwarmCheckpoint]
    tasks_lost: int
    tasks_orphaned: int
    message: str

# =============================================================================
# AXIOM MEMORY
# =============================================================================

class AxiomMemory:
    """
    Persistent memory for swarm state across restarts.
    
    Uses append-only JSONL format for crash-safe writes.
    """
    
    def __init__(self, storage_path: Optional[Path] = None):
        self.path = storage_path or get_storage_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._last_checkpoint: Optional[SwarmCheckpoint] = None
        
    # =========================================================================
    # CHECKPOINTING
    # =========================================================================
    
    def checkpoint_state(self, 
                         queue_pending: int,
                         queue_running: int = 0,
                         queue_completed: int = 0,
                         queue_failed: int = 0,
                         active_workers: int = 0,
                         checkpoint_type: str = "periodic",
                         metadata: Dict[str, Any] = None) -> SwarmCheckpoint:
        """
        Create a checkpoint of current swarm state.
        
        Args:
            queue_pending: Number of pending tasks
            queue_running: Number of running tasks
            queue_completed: Number of completed tasks
            queue_failed: Number of failed tasks
            active_workers: Number of active workers
            checkpoint_type: Type of checkpoint (pre_shutdown, post_startup, periodic)
            metadata: Additional context
            
        Returns:
            The created checkpoint
        """
        now = time.time()
        
        checkpoint = SwarmCheckpoint(
            timestamp=now,
            timestamp_iso=datetime.fromtimestamp(now).isoformat(),
            queue_pending=queue_pending,
            queue_running=queue_running,
            queue_completed=queue_completed,
            queue_failed=queue_failed,
            active_workers=active_workers,
            checkpoint_type=checkpoint_type,
            metadata=metadata or {}
        )
        
        # Append to ledger (crash-safe)
        with open(self.path, "a") as f:
            f.write(json.dumps(checkpoint.to_dict()) + "\n")
        
        self._last_checkpoint = checkpoint
        
        return checkpoint
    
    def checkpoint_pre_shutdown(self, 
                                queue_pending: int,
                                queue_running: int,
                                **kwargs) -> SwarmCheckpoint:
        """Checkpoint before planned shutdown."""
        return self.checkpoint_state(
            queue_pending=queue_pending,
            queue_running=queue_running,
            checkpoint_type="pre_shutdown",
            **kwargs
        )
    
    def checkpoint_post_startup(self,
                                queue_pending: int,
                                **kwargs) -> SwarmCheckpoint:
        """Checkpoint after startup."""
        return self.checkpoint_state(
            queue_pending=queue_pending,
            checkpoint_type="post_startup",
            **kwargs
        )
    
    # =========================================================================
    # INTEGRITY VERIFICATION
    # =========================================================================
    
    def verify_integrity(self, current_queue_pending: int) -> IntegrityReport:
        """
        Verify swarm integrity after restart.
        
        Compares current state to last pre_shutdown checkpoint.
        
        Args:
            current_queue_pending: Current pending queue length
            
        Returns:
            IntegrityReport with verification results
        """
        # Get last pre_shutdown checkpoint
        pre_shutdown = self._get_last_checkpoint_by_type("pre_shutdown")
        
        if pre_shutdown is None:
            return IntegrityReport(
                is_valid=True,
                pre_checkpoint=None,
                post_checkpoint=None,
                tasks_lost=0,
                tasks_orphaned=0,
                message="No previous shutdown checkpoint found (first run?)"
            )
        
        # Calculate expected vs actual
        expected_pending = pre_shutdown.queue_pending + pre_shutdown.queue_running
        actual_pending = current_queue_pending
        
        tasks_lost = max(0, expected_pending - actual_pending)
        tasks_orphaned = max(0, actual_pending - expected_pending)
        
        # Create post_startup checkpoint
        post_startup = self.checkpoint_post_startup(
            queue_pending=current_queue_pending,
            metadata={"verified_against": pre_shutdown.timestamp_iso}
        )
        
        # Determine validity
        is_valid = tasks_lost == 0
        
        if is_valid:
            message = f"✅ Axiom Memory: Swarm Integrity Verified ({actual_pending} tasks recovered)"
        else:
            message = f"⚠️  Axiom Memory: {tasks_lost} tasks lost during restart"
        
        print(message)
        
        return IntegrityReport(
            is_valid=is_valid,
            pre_checkpoint=pre_shutdown,
            post_checkpoint=post_startup,
            tasks_lost=tasks_lost,
            tasks_orphaned=tasks_orphaned,
            message=message
        )
    
    def _get_last_checkpoint_by_type(self, checkpoint_type: str) -> Optional[SwarmCheckpoint]:
        """Get the most recent checkpoint of a specific type."""
        if not self.path.exists():
            return None
        
        last_match = None
        
        try:
            with open(self.path, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                        if data.get("checkpoint_type") == checkpoint_type:
                            last_match = SwarmCheckpoint.from_dict(data)
                    except json.JSONDecodeError:
                        continue
        except Exception:
            pass
        
        return last_match
    
    # =========================================================================
    # HISTORY
    # =========================================================================
    
    def get_recent_checkpoints(self, count: int = 10) -> List[SwarmCheckpoint]:
        """Get the most recent checkpoints."""
        if not self.path.exists():
            return []
        
        checkpoints = []
        
        try:
            with open(self.path, "r") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        checkpoints.append(SwarmCheckpoint.from_dict(json.loads(line)))
                    except json.JSONDecodeError:
                        continue
        except Exception:
            pass
        
        return checkpoints[-count:]
    
    def clear_history(self, keep_last: int = 100):
        """Compact the ledger, keeping only the last N entries."""
        checkpoints = self.get_recent_checkpoints(keep_last)
        
        with open(self.path, "w") as f:
            for cp in checkpoints:
                f.write(json.dumps(cp.to_dict()) + "\n")
        
        print(f"🧹 Axiom Memory: Compacted to {len(checkpoints)} entries")

# =============================================================================
# GLOBAL INSTANCE
# =============================================================================

_memory: Optional[AxiomMemory] = None

def get_memory() -> AxiomMemory:
    """Get the global AxiomMemory instance."""
    global _memory
    if _memory is None:
        _memory = AxiomMemory()
    return _memory

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Axiom Memory - Swarm State Persistence")
    parser.add_argument("command", choices=["checkpoint", "verify", "history", "compact"])
    parser.add_argument("--pending", type=int, default=0, help="Pending queue length")
    parser.add_argument("--running", type=int, default=0, help="Running queue length")
    parser.add_argument("--type", default="periodic", help="Checkpoint type")
    args = parser.parse_args()
    
    memory = AxiomMemory()
    
    if args.command == "checkpoint":
        cp = memory.checkpoint_state(
            queue_pending=args.pending,
            queue_running=args.running,
            checkpoint_type=args.type
        )
        print(f"✅ Checkpoint created: {cp.timestamp_iso} ({args.type})")
        
    elif args.command == "verify":
        report = memory.verify_integrity(args.pending)
        print(f"   Tasks Lost: {report.tasks_lost}")
        print(f"   Tasks Orphaned: {report.tasks_orphaned}")
        
    elif args.command == "history":
        checkpoints = memory.get_recent_checkpoints(10)
        print(f"📜 Recent Checkpoints ({len(checkpoints)}):")
        for cp in checkpoints:
            print(f"   [{cp.checkpoint_type}] {cp.timestamp_iso} - pending={cp.queue_pending}")
            
    elif args.command == "compact":
        memory.clear_history(100)

if __name__ == "__main__":
    main()
