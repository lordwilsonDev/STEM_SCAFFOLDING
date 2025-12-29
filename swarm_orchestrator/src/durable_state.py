#!/usr/bin/env python3
"""
Durable State Manager
Persist task state transitions to survive coordinator restarts

Uses SQLite for crash-resume + idempotency guarantees
"""

import sqlite3
import json
from typing import Dict, Any, Optional, List
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class DurableStateManager:
    """
    Persist all task state transitions to disk.
    
    Key invariants:
    1. Idempotency: Same task ID never processes twice
    2. Crash-resume: Coordinator restart recovers in-flight tasks
    3. Audit trail: Full history of state transitions
    """
    
    def __init__(self, db_path: str = "data/swarm_state.db"):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        
    def _init_db(self):
        """Initialize database schema"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tasks table with full lifecycle
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                task_id TEXT PRIMARY KEY,
                idempotency_key TEXT UNIQUE NOT NULL,
                type TEXT NOT NULL,
                params TEXT NOT NULL,
                tier TEXT NOT NULL,
                priority INTEGER NOT NULL,
                status TEXT NOT NULL,
                retries INTEGER DEFAULT 0,
                worker_id TEXT,
                result TEXT,
                error TEXT,
                created_at TIMESTAMP NOT NULL,
                claimed_at TIMESTAMP,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                updated_at TIMESTAMP NOT NULL
            )
        """)
        
        # State transitions audit log
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS state_transitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                from_state TEXT NOT NULL,
                to_state TEXT NOT NULL,
                worker_id TEXT,
                reason TEXT,
                timestamp TIMESTAMP NOT NULL,
                FOREIGN KEY (task_id) REFERENCES tasks(task_id)
            )
        """)
        
        # Metrics table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT NOT NULL,
                metric_value REAL NOT NULL,
                labels TEXT,
                timestamp TIMESTAMP NOT NULL
            )
        """)
        
        # Index for fast lookups
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_status ON tasks(status)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_task_idempotency ON tasks(idempotency_key)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(metric_name, timestamp)")
        
        conn.commit()
        conn.close()
        
        logger.info(f"💾 Durable state initialized: {self.db_path}")
        
    def persist_task(self, task_id: str, idempotency_key: str, task_data: Dict[str, Any]) -> bool:
        """
        Persist a new task. Returns False if idempotency key already exists.
        
        This enforces "at-most-once" execution.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            now = datetime.now().isoformat()
            
            cursor.execute("""
                INSERT INTO tasks (
                    task_id, idempotency_key, type, params, tier, priority, 
                    status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task_id,
                idempotency_key,
                task_data['type'],
                json.dumps(task_data.get('params', {})),
                task_data['tier'],
                task_data['priority'],
                'PENDING',
                now,
                now
            ))
            
            # Log transition
            cursor.execute("""
                INSERT INTO state_transitions (task_id, from_state, to_state, timestamp)
                VALUES (?, ?, ?, ?)
            """, (task_id, 'NEW', 'PENDING', now))
            
            conn.commit()
            logger.debug(f"💾 Persisted task: {task_id} (key={idempotency_key})")
            return True
            
        except sqlite3.IntegrityError as e:
            if "idempotency_key" in str(e):
                logger.warning(f"⚠️ Duplicate idempotency key: {idempotency_key}")
                return False
            raise
        finally:
            conn.close()
            
    def transition_state(self, task_id: str, to_state: str, worker_id: Optional[str] = None, 
                        result: Optional[str] = None, error: Optional[str] = None) -> bool:
        """
        Transition task to new state with full audit trail.
        
        Returns False if task doesn't exist.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Get current state
            cursor.execute("SELECT status FROM tasks WHERE task_id = ?", (task_id,))
            row = cursor.fetchone()
            
            if not row:
                logger.error(f"❌ Task not found: {task_id}")
                return False
                
            from_state = row[0]
            now = datetime.now().isoformat()
            
            # Update task
            updates = {"status": to_state, "updated_at": now}
            
            if worker_id:
                updates["worker_id"] = worker_id
            if to_state == "CLAIMED":
                updates["claimed_at"] = now
            if to_state == "RUNNING":
                updates["started_at"] = now
            if to_state in ["COMPLETED", "FAILED", "QUARANTINED"]:
                updates["completed_at"] = now
            if result:
                updates["result"] = result
            if error:
                updates["error"] = error
                
            set_clause = ", ".join([f"{k} = ?" for k in updates.keys()])
            values = list(updates.values()) + [task_id]
            
            cursor.execute(f"UPDATE tasks SET {set_clause} WHERE task_id = ?", values)
            
            # Log transition
            cursor.execute("""
                INSERT INTO state_transitions (task_id, from_state, to_state, worker_id, timestamp)
                VALUES (?, ?, ?, ?, ?)
            """, (task_id, from_state, to_state, worker_id, now))
            
            conn.commit()
            logger.debug(f"💾 State transition: {task_id} {from_state} → {to_state}")
            return True
            
        finally:
            conn.close()
            
    def increment_retries(self, task_id: str) -> int:
        """Increment retry count and return new count"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                UPDATE tasks SET retries = retries + 1, updated_at = ?
                WHERE task_id = ?
            """, (datetime.now().isoformat(), task_id))
            
            cursor.execute("SELECT retries FROM tasks WHERE task_id = ?", (task_id,))
            row = cursor.fetchone()
            conn.commit()
            
            return row[0] if row else 0
        finally:
            conn.close()
            
    def get_pending_tasks(self) -> List[Dict[str, Any]]:
        """Get all pending tasks for crash recovery"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT task_id, type, params, tier, priority, retries
                FROM tasks
                WHERE status = 'PENDING'
                ORDER BY priority DESC, created_at ASC
            """)
            
            tasks = []
            for row in cursor.fetchall():
                tasks.append({
                    'task_id': row[0],
                    'type': row[1],
                    'params': json.loads(row[2]),
                    'tier': row[3],
                    'priority': row[4],
                    'retries': row[5]
                })
            return tasks
        finally:
            conn.close()
            
    def get_orphaned_tasks(self) -> List[str]:
        """
        Find tasks that were RUNNING when coordinator crashed.
        
        These need to be re-queued or quarantined.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                SELECT task_id FROM tasks
                WHERE status IN ('CLAIMED', 'RUNNING')
            """)
            
            return [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()
            
    def record_metric(self, metric_name: str, value: float, labels: Optional[Dict] = None):
        """Record a metric for monitoring"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
                INSERT INTO metrics (metric_name, metric_value, labels, timestamp)
                VALUES (?, ?, ?, ?)
            """, (metric_name, value, json.dumps(labels or {}), datetime.now().isoformat()))
            
            conn.commit()
        finally:
            conn.close()
            
    def get_metrics_summary(self, metric_name: str, since_minutes: int = 60) -> Dict[str, float]:
        """Get summary statistics for a metric"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            since_time = (datetime.now().timestamp() - (since_minutes * 60))
            
            cursor.execute("""
                SELECT 
                    MIN(metric_value) as min,
                    MAX(metric_value) as max,
                    AVG(metric_value) as avg,
                    COUNT(*) as count
                FROM metrics
                WHERE metric_name = ? 
                AND timestamp >= datetime(?, 'unixepoch')
            """, (metric_name, since_time))
            
            row = cursor.fetchone()
            
            if row and row[3] > 0:
                return {
                    'min': row[0],
                    'max': row[1],
                    'avg': row[2],
                    'count': row[3]
                }
            return {'count': 0}
        finally:
            conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    
    # Test
    state = DurableStateManager("test_state.db")
    
    # Test idempotency
    success = state.persist_task("task1", "key1", {
        'type': 'test',
        'params': {},
        'tier': 'worker',
        'priority': 5
    })
    print(f"First insert: {success}")  # Should be True
    
    success = state.persist_task("task2", "key1", {
        'type': 'test',
        'params': {},
        'tier': 'worker',
        'priority': 5
    })
    print(f"Duplicate key: {success}")  # Should be False (idempotency)
    
    # Test state transition
    state.transition_state("task1", "RUNNING", worker_id="worker_001")
    state.transition_state("task1", "COMPLETED", result="success")
    
    # Test metrics
    state.record_metric("spawn_latency_ms", 45.2, {'tier': 'worker'})
    state.record_metric("spawn_latency_ms", 52.1, {'tier': 'worker'})
    
    summary = state.get_metrics_summary("spawn_latency_ms")
    print(f"Metrics: {summary}")
