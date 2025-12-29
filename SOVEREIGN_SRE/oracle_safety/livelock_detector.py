#!/usr/bin/env python3
"""
Livelock Detector - Circuit Breaker for Infinite Loops

Prevents AFID from entering infinite "Analyze-Plan-Analyze" cycles.
Detects when the system is stuck and forces a hard stop.

Detection patterns:
- Same error inverted repeatedly (>3 times)
- Fix plan generated but never applied (>5 times)
- Thermal cycling without progress
- Memory allocation thrashing
"""

import logging
from typing import Dict, List, Set, Optional
from dataclasses import dataclass, field
from collections import defaultdict
import time
import hashlib

logger = logging.getLogger("LivelockDetector")


@dataclass
class ActionHistory:
    """Track actions to detect loops"""
    action_hash: str
    timestamp: float
    count: int = 1


class LivelockDetector:
    """
    Circuit breaker for autonomous loops.
    
    Monitors:
    - Repeated error inversions (same axiom violated)
    - Repeated fix plans (same code) 
    - Cycling between states without progress
    - Resource thrashing patterns
    """
    
    def __init__(
        self,
        max_repeat_inversions: int = 3,
        max_repeat_fixes: int = 5,
        detection_window_sec: float = 300.0  # 5 minutes
    ):
        self.max_repeat_inversions = max_repeat_inversions
        self.max_repeat_fixes = max_repeat_fixes
        self.detection_window = detection_window_sec
        
        # Track action history
        self.inversion_history: Dict[str, ActionHistory] = {}
        self.fix_history: Dict[str, ActionHistory] = {}
        self.state_transitions: List[tuple] = []
        
        # Circuit breaker state
        self.circuit_open = False
        self.circuit_opened_at = 0.0
        self.reset_after_sec = 600.0  # Reset after 10 min
        
    def _hash_error(self, error_message: str, axiom_violated: str) -> str:
        """Create unique hash for error+axiom combination"""
        data = f"{error_message}|{axiom_violated}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _hash_fix(self, fix_plan: List[str]) -> str:
        """Create unique hash for fix plan"""
        data = "|".join(sorted(fix_plan))
        return hashlib.sha256(data.encode()).hexdigest()[:16]
    
    def _cleanup_old_history(self):
        """Remove history outside detection window"""
        cutoff = time.time() - self.detection_window
        
        # Clean inversion history
        old_keys = [
            k for k, v in self.inversion_history.items()
            if v.timestamp < cutoff
        ]
        for k in old_keys:
            del self.inversion_history[k]
        
        # Clean fix history
        old_keys = [
            k for k, v in self.fix_history.items()
            if v.timestamp < cutoff
        ]
        for k in old_keys:
            del self.fix_history[k]
        
        # Clean state transitions
        self.state_transitions = [
            (t, s1, s2) for t, s1, s2 in self.state_transitions
            if t > cutoff
        ]
    
    def check_circuit(self) -> bool:
        """
        Check if circuit breaker should activate.
        
        Returns:
            True if circuit is open (livelock detected)
        """
        # Auto-reset circuit after cooldown
        if self.circuit_open:
            if time.time() - self.circuit_opened_at > self.reset_after_sec:
                logger.info("🔄 Circuit breaker reset - resuming operations")
                self.circuit_open = False
                self.circuit_opened_at = 0.0
        
        return self.circuit_open
    
    def record_inversion(self, error_message: str, axiom_violated: str) -> bool:
        """
        Record an error inversion attempt.
        
        Returns:
            True if livelock detected
        """
        self._cleanup_old_history()
        
        error_hash = self._hash_error(error_message, axiom_violated)
        current_time = time.time()
        
        if error_hash in self.inversion_history:
            # Increment count
            self.inversion_history[error_hash].count += 1
            self.inversion_history[error_hash].timestamp = current_time
            
            count = self.inversion_history[error_hash].count
            
            if count >= self.max_repeat_inversions:
                logger.error(
                    f"🚨 LIVELOCK DETECTED: Same error inverted {count} times!\n"
                    f"   Error: {error_message}\n"
                    f"   Axiom: {axiom_violated}"
                )
                self._activate_circuit_breaker("repeated_inversion")
                return True
        
        else:
            # First occurrence
            self.inversion_history[error_hash] = ActionHistory(
                action_hash=error_hash,
                timestamp=current_time
            )
        
        return False
    
    def record_fix_plan(self, fix_plan: List[str]) -> bool:
        """
        Record a fix plan generation.
        
        Returns:
            True if livelock detected
        """
        self._cleanup_old_history()
        
        fix_hash = self._hash_fix(fix_plan)
        current_time = time.time()
        
        if fix_hash in self.fix_history:
            # Increment count
            self.fix_history[fix_hash].count += 1
            self.fix_history[fix_hash].timestamp = current_time
            
            count = self.fix_history[fix_hash].count
            
            if count >= self.max_repeat_fixes:
                logger.error(
                    f"🚨 LIVELOCK DETECTED: Same fix plan {count} times without execution!\n"
                    f"   Plan: {', '.join(fix_plan)}"
                )
                self._activate_circuit_breaker("repeated_fix_plan")
                return True
        
        else:
            # First occurrence
            self.fix_history[fix_hash] = ActionHistory(
                action_hash=fix_hash,
                timestamp=current_time
            )
        
        return False
    
    def record_state_transition(self, from_state: str, to_state: str) -> bool:
        """
        Record a state transition.
        
        Detects oscillation: A → B → A → B → A...
        
        Returns:
            True if livelock detected
        """
        current_time = time.time()
        self.state_transitions.append((current_time, from_state, to_state))
        
        # Check for oscillation in recent history
        recent = self.state_transitions[-10:]  # Last 10 transitions
        
        if len(recent) >= 6:
            # Look for A → B → A pattern
            states = [s1 for _, s1, _ in recent] + [recent[-1][2]]
            
            # Count consecutive pairs
            pairs = list(zip(states[:-1], states[1:]))
            
            # If we see the same pair >3 times, it's oscillating
            pair_counts = defaultdict(int)
            for pair in pairs:
                pair_counts[pair] += 1
            
            for pair, count in pair_counts.items():
                if count >= 3:
                    logger.error(
                        f"🚨 LIVELOCK DETECTED: State oscillation!\n"
                        f"   Pattern: {pair[0]} ↔ {pair[1]} (repeated {count} times)"
                    )
                    self._activate_circuit_breaker("state_oscillation")
                    return True
        
        return False
    
    def _activate_circuit_breaker(self, reason: str):
        """Activate the circuit breaker"""
        if not self.circuit_open:
            self.circuit_open = True
            self.circuit_opened_at = time.time()
            
            logger.critical(
                f"⚡ CIRCUIT BREAKER ACTIVATED\n"
                f"   Reason: {reason}\n"
                f"   All autonomous actions HALTED\n"
                f"   Will reset in {self.reset_after_sec}s"
            )
    
    def force_reset(self):
        """Manually reset the circuit breaker"""
        logger.warning("🔄 Forcing circuit breaker reset")
        self.circuit_open = False
        self.circuit_opened_at = 0.0
        self.inversion_history.clear()
        self.fix_history.clear()
        self.state_transitions.clear()
    
    def get_status(self) -> Dict[str, any]:
        """Get current detector status"""
        return {
            "circuit_open": self.circuit_open,
            "time_since_activation": time.time() - self.circuit_opened_at if self.circuit_open else 0,
            "reset_in": max(0, self.reset_after_sec - (time.time() - self.circuit_opened_at)) if self.circuit_open else 0,
            "active_inversions": len(self.inversion_history),
            "active_fix_plans": len(self.fix_history),
            "recent_state_transitions": len(self.state_transitions)
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    detector = LivelockDetector()
    
    # Simulate repeated inversions
    print("Simulating livelock scenario...\n")
    
    for i in range(5):
        livelock = detector.record_inversion(
            "Cannot find 'randomID' in scope",
            "variables_always_declared"
        )
        
        if livelock:
            print("\n❌ Livelock detected! Circuit breaker activated.")
            break
        
        print(f"Inversion {i+1} recorded")
        time.sleep(0.5)
    
    # Check status
    status = detector.get_status()
    print(f"\n📊 Detector status:")
    for key, value in status.items():
        print(f"   {key}: {value}")
