#!/usr/bin/env python3
"""
SWARM INTELLIGENCE - Lord Protocol v2.0
Collective intelligence from distributed components
"""
import asyncio, json, logging, time, hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, asdict
from collections import defaultdict

LOG_DIR = Path.home() / "STEM_SCAFFOLDING" / "SOVEREIGN_COMMAND_CENTER" / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[logging.FileHandler(LOG_DIR / "swarm_intel.log"), logging.StreamHandler()])
logger = logging.getLogger("SwarmIntel")

try:
    import redis
    REDIS = redis.Redis(host='127.0.0.1', port=6379, decode_responses=True)
except:
    REDIS = None

@dataclass
class SwarmNode:
    node_id: str
    node_type: str  # guardian, worker, sentinel, etc.
    last_heartbeat: str
    status: str
    capabilities: List[str]
    load: float = 0.0
    
class SwarmKnowledgeBase:
    """Collective knowledge from all swarm nodes."""
    
    def __init__(self):
        self.failure_patterns: Dict[str, int] = defaultdict(int)
        self.recovery_strategies: Dict[str, List[str]] = {}
        self.learned_thresholds: Dict[str, float] = {}
        self.node_reputation: Dict[str, float] = defaultdict(lambda: 1.0)
        
        self.load_knowledge()
    
    def load_knowledge(self):
        """Load knowledge from Redis."""
        if REDIS:
            try:
                data = REDIS.get("sovereign:swarm:knowledge")
                if data:
                    kb = json.loads(data)
                    self.failure_patterns = defaultdict(int, kb.get("failures", {}))
                    self.recovery_strategies = kb.get("recoveries", {})
                    self.learned_thresholds = kb.get("thresholds", {})
            except:
                pass
    
    def save_knowledge(self):
        """Save knowledge to Redis."""
        if REDIS:
            try:
                REDIS.set("sovereign:swarm:knowledge", json.dumps({
                    "failures": dict(self.failure_patterns),
                    "recoveries": self.recovery_strategies,
                    "thresholds": self.learned_thresholds
                }), ex=86400)  # 24h expiry
            except:
                pass
    
    def record_failure(self, component: str, failure_type: str, context: Dict):
        """Learn from a failure."""
        key = f"{component}:{failure_type}"
        self.failure_patterns[key] += 1
        logger.info(f"🧠 Learned: {key} (count: {self.failure_patterns[key]})")
        self.save_knowledge()
    
    def record_recovery(self, component: str, failure_type: str, strategy: str, success: bool):
        """Learn from a recovery attempt."""
        key = f"{component}:{failure_type}"
        if key not in self.recovery_strategies:
            self.recovery_strategies[key] = []
        
        if success and strategy not in self.recovery_strategies[key]:
            self.recovery_strategies[key].insert(0, strategy)  # Best strategies first
            logger.info(f"🧠 Learned recovery: {key} -> {strategy}")
        
        self.save_knowledge()
    
    def get_best_recovery(self, component: str, failure_type: str) -> Optional[str]:
        """Get best known recovery strategy."""
        key = f"{component}:{failure_type}"
        strategies = self.recovery_strategies.get(key, [])
        return strategies[0] if strategies else None
    
    def update_threshold(self, metric: str, optimal_value: float):
        """Learn optimal threshold from experience."""
        if metric in self.learned_thresholds:
            # Exponential moving average
            old = self.learned_thresholds[metric]
            self.learned_thresholds[metric] = old * 0.8 + optimal_value * 0.2
        else:
            self.learned_thresholds[metric] = optimal_value
        self.save_knowledge()

class SwarmOrchestrator:
    """Coordinates swarm nodes for collective decisions."""
    
    def __init__(self):
        self.nodes: Dict[str, SwarmNode] = {}
        self.knowledge = SwarmKnowledgeBase()
        self.node_id = hashlib.md5(str(time.time()).encode()).hexdigest()[:8]
    
    def register_node(self, node: SwarmNode):
        """Register a node in the swarm."""
        self.nodes[node.node_id] = node
        if REDIS:
            REDIS.hset("sovereign:swarm:nodes", node.node_id, json.dumps(asdict(node)))
        logger.info(f"🐝 Node registered: {node.node_id} ({node.node_type})")
    
    def heartbeat(self, node_id: str, load: float = 0.0, status: str = "healthy"):
        """Update node heartbeat."""
        if node_id in self.nodes:
            self.nodes[node_id].last_heartbeat = datetime.now().isoformat()
            self.nodes[node_id].load = load
            self.nodes[node_id].status = status
            
            if REDIS:
                REDIS.hset("sovereign:swarm:nodes", node_id, json.dumps(asdict(self.nodes[node_id])))
    
    def get_active_nodes(self) -> List[SwarmNode]:
        """Get all active nodes (heartbeat within 30s)."""
        cutoff = datetime.now() - timedelta(seconds=30)
        active = []
        
        for node in self.nodes.values():
            try:
                hb = datetime.fromisoformat(node.last_heartbeat)
                if hb > cutoff:
                    active.append(node)
            except:
                pass
        
        return active
    
    def elect_leader(self, capability: str) -> Optional[SwarmNode]:
        """Elect a leader for a specific capability."""
        candidates = [n for n in self.get_active_nodes() if capability in n.capabilities]
        
        if not candidates:
            return None
        
        # Elect based on lowest load and highest reputation
        candidates.sort(key=lambda n: (n.load, -self.knowledge.node_reputation.get(n.node_id, 1.0)))
        
        return candidates[0]
    
    def collective_decision(self, decision_type: str, options: List[str]) -> str:
        """Make a collective decision based on node votes."""
        votes: Dict[str, float] = defaultdict(float)
        
        for node in self.get_active_nodes():
            # Weight vote by reputation
            weight = self.knowledge.node_reputation.get(node.node_id, 1.0)
            
            # For now, weighted random vote (would be replaced by actual node polling)
            import random
            choice = random.choice(options)
            votes[choice] += weight
        
        if not votes:
            return options[0]
        
        return max(votes.keys(), key=lambda k: votes[k])
    
    def broadcast(self, message_type: str, payload: Dict):
        """Broadcast message to all nodes via Redis."""
        if REDIS:
            REDIS.publish("sovereign:swarm:broadcast", json.dumps({
                "type": message_type,
                "payload": payload,
                "from": self.node_id,
                "timestamp": datetime.now().isoformat()
            }))
    
    async def run(self):
        """Run swarm orchestrator."""
        logger.info(f"🐝 Swarm Orchestrator started (node: {self.node_id})")
        
        # Register self
        self.register_node(SwarmNode(
            node_id=self.node_id,
            node_type="orchestrator",
            last_heartbeat=datetime.now().isoformat(),
            status="healthy",
            capabilities=["orchestration", "decision", "learning"]
        ))
        
        while True:
            # Heartbeat
            self.heartbeat(self.node_id, load=0.1)
            
            # Clean up stale nodes
            active = self.get_active_nodes()
            logger.info(f"🐝 Swarm: {len(active)} active nodes")
            
            await asyncio.sleep(10)

if __name__ == "__main__":
    asyncio.run(SwarmOrchestrator().run())
