#!/usr/bin/env python3
"""
==============================================================================
DOMAIN KNOWLEDGE GRAPH - Knowledge Consolidation Layer
==============================================================================
Lord Protocol v1.0 - Level 8 Cognition

The Domain Knowledge Graph provides:
1. CONSOLIDATION: Unified view of all system knowledge
2. GAP DETECTION: Identify missing or weak knowledge areas
3. RETRIEVAL: Semantic search across all domains
4. EVOLUTION: Track knowledge growth over time

This is the "brain's library" - used by RGDP for goal discovery.

==============================================================================
"""

import os
import json
import hashlib
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Set, Tuple
from datetime import datetime
from enum import Enum
from collections import defaultdict

# =============================================================================
# CONFIGURATION
# =============================================================================

SOVEREIGN_ROOT = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_STACK"
KNOWLEDGE_DIR = SOVEREIGN_ROOT / "Layer_10_Memory" / "semantic"
KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [KNOWLEDGE] %(message)s'
)
logger = logging.getLogger("KnowledgeGraph")

# =============================================================================
# DATA TYPES
# =============================================================================

class KnowledgeDomain(Enum):
    CODE = "code"
    ARCHITECTURE = "architecture"
    PATTERNS = "patterns"
    FAILURES = "failures"
    HARDWARE = "hardware"
    PERFORMANCE = "performance"
    SECURITY = "security"
    USER_INTENT = "user_intent"

class KnowledgeConfidence(Enum):
    HIGH = "high"         # Verified, tested
    MEDIUM = "medium"     # Observed but not verified
    LOW = "low"           # Inferred or speculated
    UNKNOWN = "unknown"   # Never observed

@dataclass
class KnowledgeNode:
    """A node in the knowledge graph."""
    id: str
    domain: KnowledgeDomain
    concept: str          # The knowledge concept
    description: str
    evidence: List[str]   # Sources/evidence for this knowledge
    confidence: KnowledgeConfidence
    relations: List[str]  # IDs of related nodes
    created_at: str
    last_accessed: str
    access_count: int = 0
    
    def to_dict(self) -> Dict:
        return {
            **asdict(self),
            "domain": self.domain.value,
            "confidence": self.confidence.value
        }

@dataclass
class KnowledgeEdge:
    """An edge connecting two knowledge nodes."""
    source_id: str
    target_id: str
    relation_type: str  # "requires", "extends", "contradicts", "implements"
    weight: float       # 0.0 to 1.0 strength
    created_at: str

@dataclass
class KnowledgeGap:
    """An identified gap in knowledge."""
    domain: KnowledgeDomain
    description: str
    severity: float      # 0.0 to 1.0
    suggested_action: str
    related_nodes: List[str]
    identified_at: str

# =============================================================================
# EXPECTED KNOWLEDGE SCHEMA
# =============================================================================

EXPECTED_KNOWLEDGE = {
    KnowledgeDomain.CODE: [
        "swiftui_best_practices",
        "combine_patterns",
        "async_await_patterns",
        "memory_management",
        "error_handling",
        "testing_strategies"
    ],
    KnowledgeDomain.ARCHITECTURE: [
        "mvvm_pattern",
        "clean_architecture",
        "dependency_injection",
        "modular_design",
        "layer_separation",
        "api_contracts"
    ],
    KnowledgeDomain.PATTERNS: [
        "hollow_shell",
        "axiom_inversion",
        "observer_pattern",
        "factory_pattern",
        "strategy_pattern",
        "singleton_pattern"
    ],
    KnowledgeDomain.FAILURES: [
        "oom_causes",
        "thermal_throttling",
        "deadlock_patterns",
        "race_conditions",
        "cascade_failures",
        "recovery_strategies"
    ],
    KnowledgeDomain.HARDWARE: [
        "amx_capabilities",
        "uma_architecture",
        "thermal_management",
        "memory_hierarchy",
        "neural_engine",
        "gpu_compute"
    ],
    KnowledgeDomain.PERFORMANCE: [
        "profiling_tools",
        "bottleneck_detection",
        "optimization_strategies",
        "caching_patterns",
        "lazy_loading",
        "prefetching"
    ],
    KnowledgeDomain.SECURITY: [
        "input_validation",
        "encryption_patterns",
        "authentication",
        "authorization",
        "audit_logging",
        "sandboxing"
    ],
    KnowledgeDomain.USER_INTENT: [
        "goal_inference",
        "context_tracking",
        "preference_learning",
        "workflow_patterns",
        "feedback_integration",
        "adaptation"
    ]
}

# =============================================================================
# KNOWLEDGE GRAPH
# =============================================================================

class DomainKnowledgeGraph:
    """
    The Domain Knowledge Graph - centralized knowledge management.
    """
    
    def __init__(self):
        self.nodes: Dict[str, KnowledgeNode] = {}
        self.edges: List[KnowledgeEdge] = []
        self.domain_index: Dict[KnowledgeDomain, Set[str]] = defaultdict(set)
        self.concept_index: Dict[str, str] = {}  # concept -> node_id
        
        self.graph_file = KNOWLEDGE_DIR / "knowledge_graph.json"
        self._load()
    
    def _load(self):
        """Load graph from disk."""
        if self.graph_file.exists():
            try:
                data = json.loads(self.graph_file.read_text())
                
                for node_data in data.get("nodes", []):
                    node = KnowledgeNode(
                        id=node_data["id"],
                        domain=KnowledgeDomain(node_data["domain"]),
                        concept=node_data["concept"],
                        description=node_data["description"],
                        evidence=node_data["evidence"],
                        confidence=KnowledgeConfidence(node_data["confidence"]),
                        relations=node_data["relations"],
                        created_at=node_data["created_at"],
                        last_accessed=node_data["last_accessed"],
                        access_count=node_data.get("access_count", 0)
                    )
                    self.nodes[node.id] = node
                    self.domain_index[node.domain].add(node.id)
                    self.concept_index[node.concept.lower()] = node.id
                
                for edge_data in data.get("edges", []):
                    edge = KnowledgeEdge(**edge_data)
                    self.edges.append(edge)
                    
            except Exception as e:
                logger.error(f"Failed to load knowledge graph: {e}")
    
    def _save(self):
        """Save graph to disk."""
        data = {
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "edges": [asdict(edge) for edge in self.edges],
            "metadata": {
                "total_nodes": len(self.nodes),
                "total_edges": len(self.edges),
                "updated_at": datetime.now().isoformat()
            }
        }
        self.graph_file.write_text(json.dumps(data, indent=2))
    
    # =========================================================================
    # NODE OPERATIONS
    # =========================================================================
    
    def add_knowledge(
        self,
        domain: KnowledgeDomain,
        concept: str,
        description: str,
        evidence: List[str] = None,
        confidence: KnowledgeConfidence = KnowledgeConfidence.MEDIUM
    ) -> KnowledgeNode:
        """Add a knowledge node."""
        node_id = hashlib.sha256(
            f"{domain.value}:{concept}".encode()
        ).hexdigest()[:12]
        
        # Check if already exists
        if node_id in self.nodes:
            # Update existing
            existing = self.nodes[node_id]
            existing.evidence.extend(evidence or [])
            existing.access_count += 1
            existing.last_accessed = datetime.now().isoformat()
            self._save()
            return existing
        
        node = KnowledgeNode(
            id=node_id,
            domain=domain,
            concept=concept,
            description=description,
            evidence=evidence or [],
            confidence=confidence,
            relations=[],
            created_at=datetime.now().isoformat(),
            last_accessed=datetime.now().isoformat()
        )
        
        self.nodes[node_id] = node
        self.domain_index[domain].add(node_id)
        self.concept_index[concept.lower()] = node_id
        
        self._save()
        logger.info(f"📚 Added knowledge: {domain.value}/{concept}")
        
        return node
    
    def get_knowledge(self, concept: str) -> Optional[KnowledgeNode]:
        """Get knowledge by concept name."""
        node_id = self.concept_index.get(concept.lower())
        if node_id and node_id in self.nodes:
            node = self.nodes[node_id]
            node.access_count += 1
            node.last_accessed = datetime.now().isoformat()
            return node
        return None
    
    def link_knowledge(
        self,
        source_concept: str,
        target_concept: str,
        relation_type: str,
        weight: float = 0.5
    ) -> bool:
        """Create a link between two knowledge nodes."""
        source_id = self.concept_index.get(source_concept.lower())
        target_id = self.concept_index.get(target_concept.lower())
        
        if not source_id or not target_id:
            return False
        
        edge = KnowledgeEdge(
            source_id=source_id,
            target_id=target_id,
            relation_type=relation_type,
            weight=weight,
            created_at=datetime.now().isoformat()
        )
        
        self.edges.append(edge)
        
        # Update node relations
        if target_id not in self.nodes[source_id].relations:
            self.nodes[source_id].relations.append(target_id)
        if source_id not in self.nodes[target_id].relations:
            self.nodes[target_id].relations.append(source_id)
        
        self._save()
        return True
    
    # =========================================================================
    # GAP DETECTION
    # =========================================================================
    
    def detect_gaps(self) -> List[KnowledgeGap]:
        """Detect gaps in knowledge based on expected schema."""
        gaps = []
        
        for domain, expected_concepts in EXPECTED_KNOWLEDGE.items():
            for concept in expected_concepts:
                if concept.lower() not in self.concept_index:
                    gap = KnowledgeGap(
                        domain=domain,
                        description=f"Missing knowledge: {concept}",
                        severity=0.7,  # Default severity
                        suggested_action=f"Learn about {concept} in {domain.value}",
                        related_nodes=list(self.domain_index.get(domain, [])),
                        identified_at=datetime.now().isoformat()
                    )
                    gaps.append(gap)
        
        # Check for low-confidence knowledge
        for node in self.nodes.values():
            if node.confidence == KnowledgeConfidence.LOW:
                gap = KnowledgeGap(
                    domain=node.domain,
                    description=f"Low confidence: {node.concept}",
                    severity=0.4,
                    suggested_action=f"Verify and strengthen knowledge of {node.concept}",
                    related_nodes=[node.id],
                    identified_at=datetime.now().isoformat()
                )
                gaps.append(gap)
        
        # Check for isolated nodes (no relations)
        for node in self.nodes.values():
            if not node.relations:
                gap = KnowledgeGap(
                    domain=node.domain,
                    description=f"Isolated knowledge: {node.concept}",
                    severity=0.3,
                    suggested_action=f"Find connections for {node.concept}",
                    related_nodes=[node.id],
                    identified_at=datetime.now().isoformat()
                )
                gaps.append(gap)
        
        # Sort by severity
        gaps.sort(key=lambda g: g.severity, reverse=True)
        
        logger.info(f"🔍 Detected {len(gaps)} knowledge gaps")
        
        return gaps
    
    def get_domain_completeness(self, domain: KnowledgeDomain) -> float:
        """Calculate completeness percentage for a domain."""
        expected = EXPECTED_KNOWLEDGE.get(domain, [])
        if not expected:
            return 1.0
        
        present = sum(
            1 for concept in expected
            if concept.lower() in self.concept_index
        )
        
        return present / len(expected)
    
    # =========================================================================
    # SEARCH & RETRIEVAL
    # =========================================================================
    
    def search(
        self,
        query: str,
        domain: KnowledgeDomain = None,
        min_confidence: KnowledgeConfidence = None
    ) -> List[KnowledgeNode]:
        """Search for knowledge by keyword."""
        results = []
        query_lower = query.lower()
        
        for node in self.nodes.values():
            # Domain filter
            if domain and node.domain != domain:
                continue
            
            # Confidence filter
            if min_confidence:
                confidence_order = [
                    KnowledgeConfidence.UNKNOWN,
                    KnowledgeConfidence.LOW,
                    KnowledgeConfidence.MEDIUM,
                    KnowledgeConfidence.HIGH
                ]
                if confidence_order.index(node.confidence) < confidence_order.index(min_confidence):
                    continue
            
            # Search in concept and description
            if query_lower in node.concept.lower() or query_lower in node.description.lower():
                results.append(node)
        
        return results
    
    def get_related(
        self,
        concept: str,
        max_depth: int = 2
    ) -> List[KnowledgeNode]:
        """Get transitively related knowledge."""
        node = self.get_knowledge(concept)
        if not node:
            return []
        
        visited = {node.id}
        related = []
        queue = [(node.id, 0)]
        
        while queue:
            current_id, depth = queue.pop(0)
            if depth >= max_depth:
                continue
            
            current = self.nodes.get(current_id)
            if not current:
                continue
            
            for rel_id in current.relations:
                if rel_id not in visited:
                    visited.add(rel_id)
                    if rel_id in self.nodes:
                        related.append(self.nodes[rel_id])
                        queue.append((rel_id, depth + 1))
        
        return related
    
    # =========================================================================
    # STATISTICS
    # =========================================================================
    
    def get_statistics(self) -> Dict:
        """Get knowledge graph statistics."""
        domain_counts = {
            domain.value: len(nodes)
            for domain, nodes in self.domain_index.items()
        }
        
        confidence_counts = defaultdict(int)
        for node in self.nodes.values():
            confidence_counts[node.confidence.value] += 1
        
        completeness = {
            domain.value: self.get_domain_completeness(domain)
            for domain in KnowledgeDomain
        }
        
        return {
            "total_nodes": len(self.nodes),
            "total_edges": len(self.edges),
            "domains": domain_counts,
            "confidence": dict(confidence_counts),
            "completeness": completeness,
            "gaps_count": len(self.detect_gaps())
        }

# =============================================================================
# KNOWLEDGE CONSOLIDATION
# =============================================================================

class KnowledgeConsolidator:
    """
    Consolidates knowledge from multiple sources into the graph.
    """
    
    def __init__(self, graph: DomainKnowledgeGraph):
        self.graph = graph
    
    def consolidate_from_codebase(self, workspace: Path):
        """Extract knowledge from codebase."""
        logger.info(f"📂 Consolidating knowledge from: {workspace}")
        
        # Scan for patterns
        patterns_found = set()
        
        for py_file in workspace.rglob("*.py"):
            try:
                content = py_file.read_text()
                
                # Detect patterns
                if "async def" in content:
                    patterns_found.add("async_await_patterns")
                if "@dataclass" in content:
                    patterns_found.add("dataclass_pattern")
                if "class.*Pattern" in content or "Strategy" in content:
                    patterns_found.add("strategy_pattern")
                    
            except:
                pass
        
        # Add found patterns to knowledge
        for pattern in patterns_found:
            self.graph.add_knowledge(
                domain=KnowledgeDomain.PATTERNS,
                concept=pattern,
                description=f"Pattern detected in codebase: {pattern}",
                evidence=[str(workspace)],
                confidence=KnowledgeConfidence.MEDIUM
            )
        
        logger.info(f"   Found {len(patterns_found)} patterns")
    
    def consolidate_from_failures(self, failure_log: Path):
        """Extract knowledge from failure logs."""
        if not failure_log.exists():
            return
        
        logger.info(f"📂 Consolidating knowledge from failures")
        
        try:
            failures = json.loads(failure_log.read_text())
            
            for failure in failures.get("failures", []):
                self.graph.add_knowledge(
                    domain=KnowledgeDomain.FAILURES,
                    concept=failure.get("type", "unknown_failure"),
                    description=failure.get("description", ""),
                    evidence=[failure.get("source", "")],
                    confidence=KnowledgeConfidence.HIGH
                )
                
        except:
            pass

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Domain Knowledge Graph")
    parser.add_argument("command", choices=["status", "gaps", "add", "search"])
    parser.add_argument("--domain", default="code")
    parser.add_argument("--concept", default="")
    parser.add_argument("--query", default="")
    args = parser.parse_args()
    
    graph = DomainKnowledgeGraph()
    
    if args.command == "status":
        stats = graph.get_statistics()
        print("\n📚 KNOWLEDGE GRAPH STATUS:\n")
        print(f"   Nodes: {stats['total_nodes']}")
        print(f"   Edges: {stats['total_edges']}")
        print(f"   Gaps: {stats['gaps_count']}")
        print("\n   Completeness by Domain:")
        for domain, pct in stats["completeness"].items():
            bar = "█" * int(pct * 10) + "░" * (10 - int(pct * 10))
            print(f"   {domain:15} [{bar}] {pct:.0%}")
        
    elif args.command == "gaps":
        gaps = graph.detect_gaps()[:10]
        print("\n🔍 TOP KNOWLEDGE GAPS:\n")
        for gap in gaps:
            print(f"   [{gap.severity:.1f}] {gap.domain.value}: {gap.description}")
        
    elif args.command == "add":
        if args.concept:
            domain = KnowledgeDomain(args.domain)
            graph.add_knowledge(
                domain=domain,
                concept=args.concept,
                description=f"Added via CLI",
                evidence=["cli_input"],
                confidence=KnowledgeConfidence.MEDIUM
            )
            print(f"✅ Added: {args.concept}")
        
    elif args.command == "search":
        if args.query:
            results = graph.search(args.query)
            print(f"\n🔎 Search results for '{args.query}':\n")
            for node in results[:10]:
                print(f"   [{node.domain.value}] {node.concept}: {node.description[:50]}")

if __name__ == "__main__":
    main()
