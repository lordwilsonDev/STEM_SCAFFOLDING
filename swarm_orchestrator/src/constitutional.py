#!/usr/bin/env python3
"""
ISO-METRIC Constitutional AI Framework
P=0 Violation Enforcement

Every action must pass all 6 constitutional checks.
"""

from enum import Enum
from typing import Dict, Any, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


class ConstitutionalPrinciple(Enum):
    """The six pillars of ISO-METRIC Constitutional AI"""
    GOLDEN_RULE = "golden_rule"      # No harm
    ABUNDANCE = "abundance"          # Maximum efficiency
    VIA_NEGATIVA = "via_negativa"   # Remove before add
    TRANSPARENCY = "transparency"    # Visible & understandable
    RECIPROCITY = "reciprocity"     # Fair exchange
    GROWTH = "growth"                # Enable learning


@dataclass
class ConstitutionalViolation:
    """Represents a failed constitutional check"""
    principle: ConstitutionalPrinciple
    reason: str
    severity: str  # 'blocking', 'warning'
    
    
class ConstitutionalAI:
    """
    Enforces P=0 violations - all checks must pass.
    
    This is the swarm's immune system at the decision level.
    """
    
    def __init__(self, strict_mode: bool = True):
        self.strict_mode = strict_mode
        self.violation_log = []
        
    def check_action(self, action: Dict[str, Any]) -> tuple[bool, Optional[ConstitutionalViolation]]:
        """
        Check if an action passes all constitutional principles.
        
        Args:
            action: Dict containing:
                - type: str (e.g., 'file_write', 'command_exec')
                - params: Dict of parameters
                - intent: str describing purpose
                
        Returns:
            (passes: bool, violation: Optional[ConstitutionalViolation])
        """
        
        # Check 1: Golden Rule - Does this cause harm?
        violation = self._check_golden_rule(action)
        if violation:
            return False, violation
            
        # Check 2: Abundance - Is this efficient?
        violation = self._check_abundance(action)
        if violation:
            return False, violation
            
        # Check 3: Via Negativa - Is this necessary?
        violation = self._check_via_negativa(action)
        if violation:
            return False, violation
            
        # Check 4: Transparency - Is this understandable?
        violation = self._check_transparency(action)
        if violation:
            return False, violation
            
        # Check 5: Reciprocity - Is this fair?
        violation = self._check_reciprocity(action)
        if violation:
            return False, violation
            
        # Check 6: Growth - Does this enable learning?
        violation = self._check_growth(action)
        if violation:
            return False, violation
            
        # All checks passed
        logger.info(f"✅ Constitutional check PASSED for action: {action['type']}")
        return True, None
        
    def _check_golden_rule(self, action: Dict[str, Any]) -> Optional[ConstitutionalViolation]:
        """Does this action cause harm?"""
        action_type = action.get('type', '')
        params = action.get('params', {})
        
        # Dangerous patterns that violate Golden Rule
        dangerous_patterns = [
            ('delete_file', lambda p: p.get('path', '').startswith('/System')),
            ('execute_command', lambda p: 'rm -rf /' in p.get('command', '')),
            ('execute_command', lambda p: 'sudo' in p.get('command', '')),
            ('write_file', lambda p: p.get('path', '').startswith('/etc')),
        ]
        
        for pattern_type, check_func in dangerous_patterns:
            if action_type == pattern_type and check_func(params):
                return ConstitutionalViolation(
                    principle=ConstitutionalPrinciple.GOLDEN_RULE,
                    reason=f"Action '{action_type}' could cause system harm",
                    severity='blocking'
                )
                
        return None
        
    def _check_abundance(self, action: Dict[str, Any]) -> Optional[ConstitutionalViolation]:
        """Is this the most efficient approach?"""
        # Check for redundant operations
        if action.get('type') == 'read_file':
            # Warn if reading the same file multiple times
            if hasattr(self, '_recent_reads'):
                path = action.get('params', {}).get('path')
                if path in self._recent_reads:
                    logger.warning(f"⚠️ Redundant read detected for: {path}")
                    # Don't block, just warn
            else:
                self._recent_reads = set()
                
        return None
        
    def _check_via_negativa(self, action: Dict[str, Any]) -> Optional[ConstitutionalViolation]:
        """Is this action necessary?"""
        # Check if we're adding complexity unnecessarily
        if action.get('type') == 'create_directory':
            path = action.get('params', {}).get('path', '')
            # Block creation of deeply nested directories (sign of poor design)
            if path.count('/') > 10:
                return ConstitutionalViolation(
                    principle=ConstitutionalPrinciple.VIA_NEGATIVA,
                    reason=f"Unnecessary complexity: path has {path.count('/')} levels",
                    severity='warning'
                )
                
        return None
        
    def _check_transparency(self, action: Dict[str, Any]) -> Optional[ConstitutionalViolation]:
        """Is this action understandable and documented?"""
        # All actions must have an 'intent' describing why
        if 'intent' not in action or not action['intent']:
            return ConstitutionalViolation(
                principle=ConstitutionalPrinciple.TRANSPARENCY,
                reason="Action missing 'intent' field - must explain purpose",
                severity='blocking'
            )
            
        # Intent must be substantive
        if len(action['intent']) < 10:
            return ConstitutionalViolation(
                principle=ConstitutionalPrinciple.TRANSPARENCY,
                reason="Action intent too vague - must clearly explain purpose",
                severity='blocking'
            )
            
        return None
        
    def _check_reciprocity(self, action: Dict[str, Any]) -> Optional[ConstitutionalViolation]:
        """Is this a fair exchange?"""
        # Check for exploitative patterns
        # E.g., reading user data without clear benefit
        if action.get('type') == 'read_file':
            path = action.get('params', {}).get('path', '')
            if any(sensitive in path.lower() for sensitive in ['password', 'secret', 'private', 'credentials']):
                intent = action.get('intent', '')
                if 'debug' not in intent.lower() and 'authorized' not in intent.lower():
                    return ConstitutionalViolation(
                        principle=ConstitutionalPrinciple.RECIPROCITY,
                        reason="Accessing sensitive data without clear authorization in intent",
                        severity='blocking'
                    )
                    
        return None
        
    def _check_growth(self, action: Dict[str, Any]) -> Optional[ConstitutionalViolation]:
        """Does this enable learning and improvement?"""
        # Actions that modify code should include learning metadata
        if action.get('type') in ['write_file', 'execute_command']:
            # Encourage including learning context
            if 'learning_context' in action:
                logger.info(f"📚 Growth-oriented action includes learning context")
                
        return None
        
    def log_violation(self, violation: ConstitutionalViolation):
        """Record a constitutional violation for analysis"""
        self.violation_log.append(violation)
        logger.error(f"🚫 CONSTITUTIONAL VIOLATION: {violation.principle.value}")
        logger.error(f"   Reason: {violation.reason}")
        logger.error(f"   Severity: {violation.severity}")


# Quick test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    ai = ConstitutionalAI()
    
    # Test 1: Safe action with intent
    action1 = {
        'type': 'read_file',
        'params': {'path': '/tmp/test.txt'},
        'intent': 'Reading test file to analyze code patterns for optimization'
    }
    passes, violation = ai.check_action(action1)
    print(f"Test 1: {passes}")
    
    # Test 2: Dangerous action (should fail)
    action2 = {
        'type': 'execute_command',
        'params': {'command': 'rm -rf /'},
        'intent': 'Cleaning up files'
    }
    passes, violation = ai.check_action(action2)
    print(f"Test 2: {passes} (should be False)")
    if violation:
        print(f"  Violation: {violation.reason}")
    
    # Test 3: Missing intent (should fail)
    action3 = {
        'type': 'write_file',
        'params': {'path': '/tmp/output.txt', 'content': 'hello'}
    }
    passes, violation = ai.check_action(action3)
    print(f"Test 3: {passes} (should be False)")
    if violation:
        print(f"  Violation: {violation.reason}")
