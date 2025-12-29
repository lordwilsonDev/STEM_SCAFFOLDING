#!/usr/bin/env python3
"""
==============================================================================
RECURSIVE GOAL DISCOVERY PLAN (RGDP)
==============================================================================
Lord Protocol v1.0 - Level 6 Cognition

The RGDP transforms the system from REACTIVE to PROACTIVE.

Instead of waiting for commands, RGDP:
1. Analyzes its own knowledge gaps
2. Identifies high-entropy areas (mess in code)
3. Decomposes goals recursively until atomic
4. Spawns sub-agents for parallel execution
5. Updates its own optimization targets

The cybernetic loop:
    PERCEIVE → ANALYZE → DECOMPOSE → EXECUTE → LEARN → REPEAT

==============================================================================
"""

import os
import json
import time
import hashlib
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Set, Optional, Tuple
from datetime import datetime
from enum import Enum
import subprocess
import ast

# =============================================================================
# CONFIGURATION
# =============================================================================

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_STACK"
RGDP_DIR = SOVEREIGN_ROOT / "Layer_12_Sovereignty" / "autonomy"
KNOWLEDGE_DIR = SOVEREIGN_ROOT / "Layer_07_Oracle" / "knowledge"

RGDP_DIR.mkdir(parents=True, exist_ok=True)
KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [RGDP] %(message)s'
)
logger = logging.getLogger("RGDP")

# =============================================================================
# DATA TYPES
# =============================================================================

class GoalStatus(Enum):
    DISCOVERED = "discovered"
    ANALYZING = "analyzing"
    DECOMPOSED = "decomposed"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    DEFERRED = "deferred"

class GoalPriority(Enum):
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4
    BACKGROUND = 5

@dataclass
class CodeEntropy:
    """Measures the 'messiness' of a code region."""
    file_path: str
    entropy_score: float  # 0.0 = clean, 1.0 = chaos
    line_count: int
    function_count: int
    complexity_indicators: List[str]
    identified_at: str

@dataclass
class Goal:
    """A goal discovered by the system."""
    id: str
    description: str
    goal_type: str  # "optimization", "cleanup", "feature", "fix"
    priority: GoalPriority
    status: GoalStatus
    parent_id: Optional[str] = None
    sub_goals: List[str] = field(default_factory=list)
    context: Dict = field(default_factory=dict)
    discovered_at: str = ""
    completed_at: Optional[str] = None
    execution_result: Optional[str] = None
    
    def is_atomic(self) -> bool:
        """An atomic goal can be executed in one action."""
        return len(self.sub_goals) == 0

@dataclass 
class GapMapEntry:
    """Represents a gap in the system's capabilities or knowledge."""
    domain: str  # "code", "knowledge", "capability", "performance"
    description: str
    severity: float  # 0.0 = minor, 1.0 = critical
    suggested_action: str
    dependencies: List[str]

# =============================================================================
# KNOWLEDGE GRAPH INTERFACE
# =============================================================================

class KnowledgeGraph:
    """
    Interface to the system's accumulated knowledge.
    Used to identify what the system DOESN'T know.
    """
    
    def __init__(self):
        self.knowledge_file = KNOWLEDGE_DIR / "knowledge_graph.json"
        self.patterns_file = KNOWLEDGE_DIR / "learned_patterns.json"
        self._load()
    
    def _load(self):
        if self.knowledge_file.exists():
            self.graph = json.loads(self.knowledge_file.read_text())
        else:
            self.graph = {
                "nodes": {},
                "edges": [],
                "domains": ["code", "architecture", "patterns", "failures"],
                "last_updated": None
            }
    
    def _save(self):
        self.graph["last_updated"] = datetime.now().isoformat()
        self.knowledge_file.write_text(json.dumps(self.graph, indent=2))
    
    def add_knowledge(self, domain: str, key: str, value: Dict):
        """Add a piece of knowledge."""
        if domain not in self.graph["nodes"]:
            self.graph["nodes"][domain] = {}
        self.graph["nodes"][domain][key] = {
            "value": value,
            "added_at": datetime.now().isoformat(),
            "access_count": 0
        }
        self._save()
    
    def query(self, domain: str, pattern: str = None) -> List[Dict]:
        """Query knowledge in a domain."""
        if domain not in self.graph["nodes"]:
            return []
        
        nodes = self.graph["nodes"][domain]
        results = []
        
        for key, data in nodes.items():
            if pattern is None or pattern.lower() in key.lower():
                data["access_count"] += 1
                results.append({"key": key, **data})
        
        return results
    
    def get_unknown_areas(self, domain: str) -> List[str]:
        """Identify areas where knowledge is sparse or missing."""
        # This is the "gap" detection - where do we lack knowledge?
        known_keys = set(self.graph["nodes"].get(domain, {}).keys())
        
        # Define expected knowledge areas per domain
        expected = {
            "code": ["architectures", "patterns", "anti-patterns", "optimizations"],
            "architecture": ["layers", "dependencies", "interfaces", "protocols"],
            "patterns": ["axioms", "inversions", "transforms", "compositions"],
            "failures": ["causes", "recoveries", "preventions", "indicators"]
        }
        
        expected_keys = set(expected.get(domain, []))
        gaps = expected_keys - known_keys
        
        return list(gaps)

# =============================================================================
# CODE ENTROPY ANALYZER
# =============================================================================

class EntropyAnalyzer:
    """
    Analyzes code to find high-entropy (messy) regions.
    These become targets for optimization goals.
    """
    
    COMPLEXITY_INDICATORS = [
        ("nested_loops", r"for.*:.*\n.*for.*:"),
        ("long_functions", "function > 50 lines"),
        ("deep_nesting", "indentation > 4 levels"),
        ("magic_numbers", "numeric literals without constants"),
        ("god_classes", "class with > 10 methods"),
        ("duplicate_code", "similar blocks detected"),
    ]
    
    def __init__(self, workspace_root: Path):
        self.workspace = workspace_root
        self.entropy_cache: Dict[str, CodeEntropy] = {}
    
    def analyze_file(self, file_path: Path) -> Optional[CodeEntropy]:
        """Analyze a single file for entropy indicators."""
        if not file_path.exists():
            return None
        
        try:
            content = file_path.read_text()
            lines = content.split('\n')
            
            indicators = []
            entropy = 0.0
            
            # Line count penalty
            line_count = len(lines)
            if line_count > 500:
                indicators.append("excessive_length")
                entropy += 0.2
            
            # Function count (approximation)
            func_count = content.count('def ') + content.count('func ') + content.count('fn ')
            
            # Nesting depth (approximation)
            max_indent = max((len(line) - len(line.lstrip())) for line in lines if line.strip())
            if max_indent > 16:  # 4 levels of 4-space indent
                indicators.append("deep_nesting")
                entropy += 0.15
            
            # TODO detection
            todo_count = content.lower().count('todo') + content.lower().count('fixme')
            if todo_count > 5:
                indicators.append("unfinished_work")
                entropy += 0.1 * min(todo_count / 5, 1.0)
            
            # Comment ratio (too low = underexplained)
            comment_lines = sum(1 for line in lines if line.strip().startswith(('#', '//', '/*', '*')))
            comment_ratio = comment_lines / max(line_count, 1)
            if comment_ratio < 0.05:
                indicators.append("under_documented")
                entropy += 0.1
            
            # Duplicate detection (simple)
            line_set = set(line.strip() for line in lines if len(line.strip()) > 20)
            if len(line_set) < len(lines) * 0.7:
                indicators.append("potential_duplicates")
                entropy += 0.15
            
            # Try count (error handling complexity)
            try_count = content.count('try:') + content.count('try {')
            if try_count > 10:
                indicators.append("complex_error_handling")
                entropy += 0.1
            
            return CodeEntropy(
                file_path=str(file_path),
                entropy_score=min(entropy, 1.0),
                line_count=line_count,
                function_count=func_count,
                complexity_indicators=indicators,
                identified_at=datetime.now().isoformat()
            )
            
        except Exception as e:
            logger.debug(f"Failed to analyze {file_path}: {e}")
            return None
    
    def scan_workspace(self, extensions: List[str] = None) -> List[CodeEntropy]:
        """Scan workspace for high-entropy files."""
        if extensions is None:
            extensions = ['.py', '.swift', '.rs', '.ts', '.js']
        
        results = []
        
        for ext in extensions:
            for file_path in self.workspace.rglob(f'*{ext}'):
                # Skip common non-source directories
                if any(skip in str(file_path) for skip in ['node_modules', '.git', 'build', 'dist']):
                    continue
                
                entropy = self.analyze_file(file_path)
                if entropy and entropy.entropy_score > 0.3:  # Only high entropy
                    results.append(entropy)
        
        # Sort by entropy (highest first)
        results.sort(key=lambda x: x.entropy_score, reverse=True)
        
        return results

# =============================================================================
# GOAL DECOMPOSER
# =============================================================================

class GoalDecomposer:
    """
    Recursively decomposes goals until they are atomic.
    
    A goal is atomic when it can be completed in ONE action:
    - "Fix typo in line 42" = atomic
    - "Refactor authentication system" = NOT atomic (needs decomposition)
    """
    
    ATOMIC_VERBS = ["add", "remove", "rename", "fix", "update", "delete", "create"]
    COMPLEX_VERBS = ["refactor", "optimize", "redesign", "implement", "integrate"]
    
    def __init__(self, knowledge: KnowledgeGraph):
        self.knowledge = knowledge
        self.decomposition_cache: Dict[str, List[Goal]] = {}
    
    def is_atomic(self, goal: Goal) -> bool:
        """Check if a goal can be executed in one action."""
        desc_lower = goal.description.lower()
        
        # Check for atomic verbs
        for verb in self.ATOMIC_VERBS:
            if desc_lower.startswith(verb):
                return True
        
        # Check for complex verbs
        for verb in self.COMPLEX_VERBS:
            if verb in desc_lower:
                return False
        
        # Heuristic: short descriptions are more likely atomic
        if len(goal.description.split()) <= 10:
            return True
        
        return False
    
    def decompose(self, goal: Goal, max_depth: int = 5) -> List[Goal]:
        """
        Recursively decompose a goal into atomic sub-goals.
        
        Returns a flat list of all atomic goals.
        """
        if max_depth <= 0:
            logger.warning(f"Max decomposition depth reached for: {goal.description}")
            return [goal]
        
        if self.is_atomic(goal):
            return [goal]
        
        # Generate sub-goals based on goal type
        sub_goals = self._generate_sub_goals(goal)
        
        # Recursively decompose each sub-goal
        atomic_goals = []
        for sub in sub_goals:
            sub.parent_id = goal.id
            goal.sub_goals.append(sub.id)
            
            decomposed = self.decompose(sub, max_depth - 1)
            atomic_goals.extend(decomposed)
        
        return atomic_goals
    
    def _generate_sub_goals(self, goal: Goal) -> List[Goal]:
        """Generate sub-goals for a complex goal."""
        sub_goals = []
        
        if "refactor" in goal.description.lower():
            # Refactoring decomposes into: analyze, extract, rename, test
            phases = [
                ("Analyze current implementation", "analyze"),
                ("Extract reusable components", "extract"),
                ("Rename for clarity", "rename"),
                ("Update tests", "test"),
                ("Validate behavior", "validate")
            ]
            for desc, phase in phases:
                sub_goals.append(self._create_sub_goal(goal, f"{desc}: {goal.context.get('target', 'unknown')}", phase))
        
        elif "optimize" in goal.description.lower():
            # Optimization decomposes into: profile, identify, optimize, benchmark
            phases = [
                ("Profile performance", "profile"),
                ("Identify bottlenecks", "identify"),
                ("Apply optimization", "optimize"),
                ("Benchmark results", "benchmark")
            ]
            for desc, phase in phases:
                sub_goals.append(self._create_sub_goal(goal, f"{desc}: {goal.context.get('target', 'unknown')}", phase))
        
        elif "implement" in goal.description.lower():
            # Implementation decomposes into: design, implement, test, document
            phases = [
                ("Design interface", "design"),
                ("Implement core logic", "implement"),
                ("Write tests", "test"),
                ("Add documentation", "document")
            ]
            for desc, phase in phases:
                sub_goals.append(self._create_sub_goal(goal, f"{desc}: {goal.context.get('target', 'unknown')}", phase))
        
        else:
            # Generic decomposition: break by keywords
            sub_goals.append(self._create_sub_goal(goal, f"Analyze: {goal.description}", "analyze"))
            sub_goals.append(self._create_sub_goal(goal, f"Execute: {goal.description}", "execute"))
            sub_goals.append(self._create_sub_goal(goal, f"Verify: {goal.description}", "verify"))
        
        return sub_goals
    
    def _create_sub_goal(self, parent: Goal, description: str, phase: str) -> Goal:
        """Create a sub-goal with inherited context."""
        goal_id = hashlib.sha256(f"{parent.id}:{description}".encode()).hexdigest()[:12]
        
        return Goal(
            id=goal_id,
            description=description,
            goal_type=parent.goal_type,
            priority=parent.priority,
            status=GoalStatus.DISCOVERED,
            parent_id=parent.id,
            context={**parent.context, "phase": phase},
            discovered_at=datetime.now().isoformat()
        )

# =============================================================================
# RECURSIVE GOAL DISCOVERY PLAN (RGDP)
# =============================================================================

class RGDP:
    """
    The Recursive Goal Discovery Plan - Level 6 Cognition.
    
    This is the "proactive brain" of the Sovereign Stack.
    
    Cycle:
    1. PERCEIVE: Scan codebase and knowledge for gaps
    2. ANALYZE: Identify high-entropy areas and missing capabilities
    3. GOAL_GEN: Generate goals to address gaps
    4. DECOMPOSE: Break goals into atomic tasks
    5. PRIORITIZE: Order by impact and urgency
    6. LEARN: Update knowledge from execution results
    """
    
    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.knowledge = KnowledgeGraph()
        self.entropy_analyzer = EntropyAnalyzer(workspace)
        self.decomposer = GoalDecomposer(self.knowledge)
        
        self.goals: Dict[str, Goal] = {}
        self.gap_map: List[GapMapEntry] = []
        
        self._load_state()
    
    def _load_state(self):
        state_file = RGDP_DIR / "rgdp_state.json"
        if state_file.exists():
            try:
                data = json.loads(state_file.read_text())
                # Reconstruct goals
                for gd in data.get("goals", []):
                    goal = Goal(**gd)
                    goal.priority = GoalPriority(gd["priority"])
                    goal.status = GoalStatus(gd["status"])
                    self.goals[goal.id] = goal
            except Exception as e:
                logger.error(f"Failed to load RGDP state: {e}")
    
    def _save_state(self):
        state_file = RGDP_DIR / "rgdp_state.json"
        data = {
            "goals": [
                {**asdict(g), "priority": g.priority.value, "status": g.status.value}
                for g in self.goals.values()
            ],
            "last_discovery": datetime.now().isoformat(),
            "total_goals": len(self.goals),
            "completed": sum(1 for g in self.goals.values() if g.status == GoalStatus.COMPLETED)
        }
        state_file.write_text(json.dumps(data, indent=2))
    
    # =========================================================================
    # STAGE 1: GOAL RECOGNITION
    # =========================================================================
    
    def discover_goals(self) -> List[Goal]:
        """
        Stage 1: Goal Recognition
        
        Query the knowledge graph and codebase to identify:
        - High-entropy code regions (need cleanup)
        - Knowledge gaps (need learning)
        - Missing capabilities (need implementation)
        - Performance issues (need optimization)
        """
        logger.info("🔍 STAGE 1: GOAL RECOGNITION")
        discovered = []
        
        # 1. Scan for high-entropy code
        logger.info("  Scanning for high-entropy code...")
        entropy_results = self.entropy_analyzer.scan_workspace()
        
        for entropy in entropy_results[:10]:  # Top 10 messiest files
            goal = Goal(
                id=hashlib.sha256(entropy.file_path.encode()).hexdigest()[:12],
                description=f"Reduce entropy in {Path(entropy.file_path).name}",
                goal_type="cleanup",
                priority=GoalPriority.MEDIUM if entropy.entropy_score < 0.7 else GoalPriority.HIGH,
                status=GoalStatus.DISCOVERED,
                context={
                    "file": entropy.file_path,
                    "entropy": entropy.entropy_score,
                    "indicators": entropy.complexity_indicators
                },
                discovered_at=datetime.now().isoformat()
            )
            discovered.append(goal)
            self.goals[goal.id] = goal
        
        # 2. Identify knowledge gaps
        logger.info("  Identifying knowledge gaps...")
        for domain in ["code", "architecture", "patterns", "failures"]:
            gaps = self.knowledge.get_unknown_areas(domain)
            for gap in gaps:
                goal = Goal(
                    id=hashlib.sha256(f"{domain}:{gap}".encode()).hexdigest()[:12],
                    description=f"Learn about {gap} in {domain} domain",
                    goal_type="learning",
                    priority=GoalPriority.LOW,
                    status=GoalStatus.DISCOVERED,
                    context={"domain": domain, "topic": gap},
                    discovered_at=datetime.now().isoformat()
                )
                discovered.append(goal)
                self.goals[goal.id] = goal
        
        # 3. Generate optimization goals based on patterns
        logger.info("  Generating optimization goals...")
        # Check for common optimization opportunities
        optimization_targets = [
            ("memory", "Optimize memory usage in ML inference"),
            ("startup", "Reduce application startup time"),
            ("compilation", "Improve incremental build performance")
        ]
        
        for target, description in optimization_targets:
            goal = Goal(
                id=hashlib.sha256(f"optimize:{target}".encode()).hexdigest()[:12],
                description=description,
                goal_type="optimization",
                priority=GoalPriority.MEDIUM,
                status=GoalStatus.DISCOVERED,
                context={"target": target},
                discovered_at=datetime.now().isoformat()
            )
            discovered.append(goal)
            self.goals[goal.id] = goal
        
        logger.info(f"  ✓ Discovered {len(discovered)} new goals")
        self._save_state()
        
        return discovered
    
    # =========================================================================
    # STAGE 2: DECOMPOSITION
    # =========================================================================
    
    def decompose_all_goals(self) -> Dict[str, List[Goal]]:
        """
        Stage 2: Goal Decomposition
        
        Break all non-atomic goals into atomic sub-tasks.
        """
        logger.info("🔀 STAGE 2: GOAL DECOMPOSITION")
        
        decomposition_map = {}
        
        for goal_id, goal in list(self.goals.items()):
            if goal.status == GoalStatus.DISCOVERED and not goal.is_atomic():
                logger.info(f"  Decomposing: {goal.description[:50]}...")
                
                atomic_goals = self.decomposer.decompose(goal)
                decomposition_map[goal_id] = atomic_goals
                
                goal.status = GoalStatus.DECOMPOSED
                
                # Add atomic goals to main registry
                for ag in atomic_goals:
                    if ag.id not in self.goals:
                        self.goals[ag.id] = ag
        
        logger.info(f"  ✓ Created {sum(len(v) for v in decomposition_map.values())} atomic tasks")
        self._save_state()
        
        return decomposition_map
    
    # =========================================================================
    # STAGE 3: PRIORITIZATION
    # =========================================================================
    
    def get_priority_queue(self) -> List[Goal]:
        """
        Stage 3: Prioritization
        
        Return goals ordered by priority and readiness.
        """
        logger.info("📊 STAGE 3: PRIORITIZATION")
        
        # Filter to atomic, non-completed goals
        executable = [
            g for g in self.goals.values()
            if g.is_atomic() and g.status in [GoalStatus.DISCOVERED, GoalStatus.DECOMPOSED]
        ]
        
        # Sort by priority (lower enum value = higher priority)
        executable.sort(key=lambda g: (g.priority.value, g.discovered_at))
        
        logger.info(f"  ✓ {len(executable)} goals ready for execution")
        
        return executable
    
    # =========================================================================
    # MAIN LOOP
    # =========================================================================
    
    def run_discovery_cycle(self) -> List[Goal]:
        """
        Run one complete discovery cycle.
        
        This is the main entry point for autonomous operation.
        """
        logger.info("=" * 60)
        logger.info("🧠 RGDP - DISCOVERY CYCLE STARTING")
        logger.info("=" * 60)
        
        # Stage 1: Discover new goals
        new_goals = self.discover_goals()
        
        # Stage 2: Decompose complex goals
        decomposed = self.decompose_all_goals()
        
        # Stage 3: Get prioritized queue
        queue = self.get_priority_queue()
        
        logger.info("")
        logger.info("=" * 60)
        logger.info(f"🎯 DISCOVERY CYCLE COMPLETE")
        logger.info(f"   New goals: {len(new_goals)}")
        logger.info(f"   Total goals: {len(self.goals)}")
        logger.info(f"   Executable: {len(queue)}")
        logger.info("=" * 60)
        
        return queue[:10]  # Return top 10 for immediate execution

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Recursive Goal Discovery Plan")
    parser.add_argument("command", choices=["discover", "status", "queue"])
    parser.add_argument("--workspace", default=str(Path.home() / "STEM_SCAFFOLDING"))
    args = parser.parse_args()
    
    rgdp = RGDP(Path(args.workspace))
    
    if args.command == "discover":
        goals = rgdp.run_discovery_cycle()
        print("\n🎯 TOP GOALS FOR EXECUTION:")
        for i, goal in enumerate(goals[:5], 1):
            print(f"  {i}. [{goal.priority.name}] {goal.description}")
        
    elif args.command == "status":
        print(f"\n📊 RGDP STATUS:")
        print(f"   Total goals: {len(rgdp.goals)}")
        by_status = {}
        for g in rgdp.goals.values():
            by_status[g.status.value] = by_status.get(g.status.value, 0) + 1
        for status, count in by_status.items():
            print(f"   {status}: {count}")
        
    elif args.command == "queue":
        queue = rgdp.get_priority_queue()
        print("\n📋 EXECUTION QUEUE:")
        for i, goal in enumerate(queue[:10], 1):
            print(f"  {i}. [{goal.priority.name}] {goal.description[:60]}")

if __name__ == "__main__":
    main()
