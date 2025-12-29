# CHAOS TEST FIXES - SURGICAL CORRECTIONS

## Issue 1: Flood Test - Wrong Math

**Problem:** Timeout at 60s but with max_workers=2 and 2s/task, theoretical throughput is only 1 task/s = 100s needed.

**Root Cause:** `chaos_tests.py` line 176:
```python
if time.time() - start_time > 60:  # Timeout after 1 min
```

**Fix Options:**

### Option A: Compute Expected Time (BEST - Deterministic)
```python
# In test_2_flood(), after submitting tasks:
max_workers = self.coordinator.worker_manager.max_workers_per_tier[TaskTier.WORKER]
mean_task_duration = 2  # seconds
expected_time = math.ceil(100 / max_workers) * mean_task_duration
timeout = expected_time * 1.5  # 50% buffer

# Then use:
if time.time() - start_time > timeout:
    break
```

### Option B: Increase Timeout (SIMPLE)
```python
if time.time() - start_time > 120:  # Timeout after 2 min (was 60)
```

### Option C: Increase Worker Concurrency
```python
# In WorkerManager __init__:
self.max_workers_per_tier = max_workers_per_tier or {
    TaskTier.WORKER: 10,  # Increased from default (was limiting to ~2)
    ...
}
```

**Recommended:** Option A (deterministic + mathematically correct)

---

## Issue 2: Poison Pill - Doesn't Actually Poison

**Problem:** Task type `poison_pill` is not implemented to fail; it just runs as a normal task.

**Root Cause:** `coordinator.py` line 165-172:
```python
async def _execute_task(self, worker_id: str, task: Task):
    # Simulates all tasks the same way
    execution_time = {
        TaskTier.WORKER: 2,
        TaskTier.REASONER: 5,
        TaskTier.STRATEGIST: 10
    }[task.tier]
    
    await asyncio.sleep(execution_time)
    # Always succeeds
```

**Fix:**
```python
async def _execute_task(self, worker_id: str, task: Task):
    try:
        # Check for poison pill
        if task.type == 'poison_pill' or task.params.get('always_fail'):
            # Deterministic failure
            raise RuntimeError(f"Poison pill task designed to fail")
        
        # Normal execution...
        execution_time = {...}[task.tier]
        await asyncio.sleep(execution_time)
        
        result = {...}
        await self.task_queue.complete_task(task.id, result)
        ...
```

**Test Criteria Update:**
```python
# In test_3_poison_pill():
# Success if:
# 1. Failed count >= 1 (task failed after retries)
# 2. Health remains 100% (system didn't crash)

passed = (
    status['queue']['failed'] >= 1 and
    status['health']['health_percentage'] == 100
)
```

---

## Issue 3: Restart Test - Only Proves Graceful Shutdown, Not Crash-Resume

**Problem:** Test shows graceful stop, but doesn't prove crash-resume correctness.

**What It Currently Proves:**
✅ `stop()` terminates workers cleanly  
✅ No zombie processes left behind

**What It Doesn't Prove:**
❌ Tasks persisted to disk  
❌ RUNNING tasks reclaimed after restart  
❌ Idempotency prevents double-execution

**Real SRE-Grade Fix:**

### Step 1: Integrate Durable State
```python
# In Coordinator.__init__():
from durable_state import DurableStateManager

self.durable_state = DurableStateManager("data/swarm_state.db")
```

### Step 2: Persist on Submit
```python
# In Coordinator.submit_task():
task = Task(...)
task_id = await self.task_queue.submit(task)

# Persist with idempotency key
idempotency_key = f"{task.type}_{hash(json.dumps(task.params, sort_keys=True))}"
self.durable_state.persist_task(task_id, idempotency_key, {
    'type': task.type,
    'params': task.params,
    'tier': task.tier.value,
    'priority': task.priority
})

return task_id
```

### Step 3: Recover Orphans on Startup
```python
# In Coordinator.start(), before starting orchestration loop:
orphaned_task_ids = self.durable_state.get_orphaned_tasks()
if orphaned_task_ids:
    logger.info(f"💾 Recovering {len(orphaned_task_ids)} orphaned tasks")
    for task_id in orphaned_task_ids:
        # Re-queue with PENDING status
        self.durable_state.transition_state(task_id, "PENDING")
```

### Step 4: Update State Transitions
```python
# In _execute_task():
# Before execution:
self.durable_state.transition_state(task.id, "RUNNING", worker_id)

# On completion:
self.durable_state.transition_state(task.id, "COMPLETED", worker_id, result=json.dumps(result))

# On failure:
self.durable_state.transition_state(task.id, "FAILED", worker_id, error=str(e))
```

### Step 5: Update Test Criteria
```python
# In test_4_coordinator_restart():

# Before restart:
status_before = await self.coordinator.get_status()
tasks_before = status_before['queue']['pending'] + status_before['queue']['running']

# After restart:
# Give time for orphan recovery
await asyncio.sleep(5)

status_after = await self.coordinator.get_status()

# Success if:
# 1. All tasks present (pending or completed)
# 2. No orphans (running should be 0 immediately after restart, then fill as tasks execute)
tasks_recovered = status_after['queue']['pending'] + status_after['queue']['completed']

passed = tasks_recovered >= tasks_before
details = f"Before: {tasks_before}, Recovered: {tasks_recovered}, No orphans: {status_after['queue']['running'] == 0}"
```

---

## Summary of Fixes

| Issue | Line | Fix Type | Impact |
|-------|------|----------|--------|
| **Flood timeout** | chaos_tests.py:176 | Compute expected time | Deterministic pass/fail |
| **Poison pill** | coordinator.py:165 | Add failure mode | Actually tests retry logic |
| **Restart** | coordinator.py:58 | Add DB persistence | Proves crash-resume |

---

## Implementation Priority

1. **Poison Pill** (5 min) - Add `if task.type == 'poison_pill': raise`
2. **Flood Math** (5 min) - Compute expected time from max_workers
3. **Crash-Resume** (20 min) - Integrate durable_state fully

**Total Time:** ~30 minutes to true production-grade correctness
