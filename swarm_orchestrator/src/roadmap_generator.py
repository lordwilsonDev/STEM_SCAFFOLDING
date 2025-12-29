#!/usr/bin/env python3
"""
Sovereignty Roadmap Generator - Gap Analysis & 90-Day Plan

Analyzes sovereignty gaps and generates actionable improvement roadmap
with milestones, dependencies, and resource allocation.
"""

from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from dataclasses import dataclass
import json
import logging

logger = logging.getLogger(__name__)


@dataclass
class SovereigntyGap:
    """A gap in sovereignty that needs fixing"""
    obligation_id: str
    obligation_name: str
    current_value: float
    target_value: float
    unit: str
    current_score: float
    max_score: float
    gap_points: float
    priority: float
    estimated_days: int
    dependencies: List[str]
    remediation: str


class SovereigntyRoadmap:
    """Generates and tracks sovereignty improvement roadmap"""
    
    def __init__(self, current_score: float = 8.8, target_score: float = 9.6):
        self.current_score = current_score
        self.target_score = target_score
        self.gaps = []
        self.timeline = {}
        
    def analyze_gaps(self, proof_results: Dict) -> List[SovereigntyGap]:
        """Analyze proof obligation gaps and generate improvement plan"""
        gaps = []
        
        for po_id, result in proof_results.items():
            if result.status in ["FAIL", "WARN"]:
                obligation = result.obligation
                
                # Calculate gap
                if obligation.threshold_max:
                    target = obligation.threshold_max
                    gap_severity = (result.value - target) / target
                else:
                    target = obligation.threshold_min
                    gap_severity = (target - result.value) / target
                
                # Points available
                max_points = obligation.weight * 10
                current_points = result.score_contrib
                gap_points = max_points - current_points
                
                # Priority calculation
                priority = self._calculate_priority(
                    gap_severity, 
                    gap_points,
                    result.status
                )
                
                # Effort estimation
                effort_days = self._estimate_effort(po_id, gap_severity)
                
                # Dependencies
                deps = self._identify_dependencies(po_id)
                
                gap = SovereigntyGap(
                    obligation_id=po_id,
                    obligation_name=obligation.name,
                    current_value=result.value,
                    target_value=target,
                    unit=result.unit,
                    current_score=current_points,
                    max_score=max_points,
                    gap_points=gap_points,
                    priority=priority,
                    estimated_days=effort_days,
                    dependencies=deps,
                    remediation=self._get_remediation_steps(po_id, result)
                )
                
                gaps.append(gap)
        
        # Sort by priority
        gaps.sort(key=lambda x: x.priority, reverse=True)
        self.gaps = gaps
        return gaps
    
    def _calculate_priority(self, gap_severity: float, gap_points: float, status: str) -> float:
        """Calculate priority score for improvement"""
        # Higher weight = more important
        # Failing is worse than warning
        # Larger gap = more important
        
        weight_factor = gap_points  # Direct points impact
        severity_factor = abs(gap_severity) * 2  # How far off we are
        status_factor = 3.0 if status == "FAIL" else 1.5
        
        return weight_factor * severity_factor * status_factor
    
    def _estimate_effort(self, po_id: str, gap_severity: float) -> int:
        """Estimate effort in days based on obligation type"""
        base_effort = {
            "PO-01": 3,   # Queue drain - optimize scheduling
            "PO-02": 5,   # Spawn rate - implement pooling
            "PO-03": 2,   # Retry containment - logic fix
            "PO-04": 1,   # P-Core residency - QoS hints
            "PO-05": 5,   # Spawn tax - pooling implementation
            "PO-06": 3,   # Memory pressure - profiling + optimization
            "PO-07": 4,   # Notification - infrastructure work
            "PO-08": 2,   # Thermal - monitoring setup
            "PO-09": 7,   # Economic ROI - business process
            "PO-10": 1,   # Constitutional - logic enforcement
        }
        
        # Adjust for severity
        effort = base_effort.get(po_id, 3)
        if gap_severity > 0.5:  # Large gap
            effort = int(effort * 1.5)
        
        return effort
    
    def _identify_dependencies(self, po_id: str) -> List[str]:
        """Identify which other POs this depends on"""
        dependency_map = {
            "PO-01": [],  # Queue drain - foundational
            "PO-02": ["PO-05"],  # Spawn rate depends on spawn tax fix
            "PO-03": ["PO-01"],  # Retry containment depends on queue
            "PO-04": [],  # P-Core residency - independent
            "PO-05": ["PO-04"],  # Spawn tax benefits from P-core
            "PO-06": ["PO-02", "PO-05"],  # Memory depends on pooling
            "PO-07": ["PO-01"],  # Notifications depend on queue
            "PO-08": [],  # Thermal - independent monitoring
            "PO-09": ["PO-01", "PO-02", "PO-03"],  # ROI depends on core metrics
            "PO-10": [],  # Constitutional - independent
        }
        return dependency_map.get(po_id, [])
    
    def _get_remediation_steps(self, po_id: str, result) -> str:
        """Get specific remediation steps for this PO"""
        remediation_map = {
            "PO-01": """
1. Profile task execution to find bottlenecks
2. Optimize worker assignment algorithm
3. Reduce coordination overhead
4. Add batch processing for small tasks
""",
            "PO-02": """
1. Implement worker pool with pre-warmed processes
2. Add worker recycling after N tasks
3. Set max spawn rate limit
4. Monitor spawn rate continuously
""",
            "PO-03": """
1. Add exponential backoff for retries
2. Implement circuit breaker pattern
3. Quarantine tasks after max retries
4. Add retry budget per task type
""",
            "PO-04": """
1. Add os.setpriority(-10) to worker processes
2. Test with powermetrics to verify P-core usage
3. Add QoS class hints for macOS
4. Monitor core residency continuously
""",
            "PO-05": """
1. Measure current spawn tax breakdown
2. Implement worker pooling
3. Optimize import statements (lazy loading)
4. Use multiprocessing for faster IPC
""",
            "PO-06": """
1. Profile memory usage per worker
2. Add memory limits per worker
3. Implement worker recycling
4. Optimize data structures for memory efficiency
""",
            "PO-07": """
1. Implement LISTEN/NOTIFY triple-redundancy
2. Add notification audit table
3. Set up reconciliation channel
4. Monitor delivery rate
""",
            "PO-08": """
1. Set up continuous temperature monitoring
2. Add thermal throttling detection
3. Implement degradation on high temp
4. Alert on sustained high temperature
""",
            "PO-09": """
1. Calculate prevention value for each feature
2. Track operational costs accurately
3. Implement ROI-based feature gating
4. Review quarterly
""",
            "PO-10": """
1. Ensure all actions pass constitutional check
2. Log all violations
3. Add P=0 violation alerts
4. Review violation patterns monthly
"""
        }
        
        return remediation_map.get(po_id, result.obligation.remediation)
    
    def generate_90_day_plan(self) -> Dict:
        """Generate 90-day sovereignty improvement plan"""
        if not self.gaps:
            return {"error": "No gaps analyzed yet. Run analyze_gaps() first."}
        
        plan = {
            "summary": {
                "current_score": self.current_score,
                "target_score": self.target_score,
                "total_gaps": len(self.gaps),
                "total_points_available": sum(g.gap_points for g in self.gaps),
                "total_effort_days": sum(g.estimated_days for g in self.gaps),
            },
            "phases": {},
            "milestones": [],
            "weekly_plan": {},
            "resource_requirements": {},
            "risks": []
        }
        
        # Organize into phases
        phases = self._create_phases()
        plan["phases"] = phases
        
        # Create weekly breakdown
        weekly = self._create_weekly_plan(phases)
        plan["weekly_plan"] = weekly
        
        # Define milestones
        milestones = self._create_milestones(phases)
        plan["milestones"] = milestones
        
        # Resource requirements
        plan["resource_requirements"] = {
            "engineering_days": sum(g.estimated_days for g in self.gaps),
            "engineer_count": 1,  # Solo developer or small team
            "timeline_days": 90,
            "budget_estimate": sum(g.estimated_days for g in self.gaps) * 1000  # $1000/day
        }
        
        # Risks
        plan["risks"] = self._identify_risks()
        
        self.timeline = plan
        return plan
    
    def _create_phases(self) -> Dict:
        """Organize gaps into implementation phases"""
        phases = {
            "Phase 1: Quick Wins (Weeks 1-2)": {
                "goals": "Fix high-impact, low-effort items",
                "items": [],
                "expected_score_increase": 0.0
            },
            "Phase 2: Infrastructure (Weeks 3-6)": {
                "goals": "Build foundational improvements",
                "items": [],
                "expected_score_increase": 0.0
            },
            "Phase 3: Optimization (Weeks 7-10)": {
                "goals": "Tune and optimize system",
                "items": [],
                "expected_score_increase": 0.0
            },
            "Phase 4: Validation (Weeks 11-13)": {
                "goals": "Test and verify all improvements",
                "items": [],
                "expected_score_increase": 0.0
            }
        }
        
        for gap in self.gaps:
            # Quick wins: < 3 days AND high priority
            if gap.estimated_days <= 2 and gap.priority > 5:
                phase = "Phase 1: Quick Wins (Weeks 1-2)"
            # Infrastructure: spawn rate, spawn tax, pooling
            elif gap.obligation_id in ["PO-02", "PO-05", "PO-07"]:
                phase = "Phase 2: Infrastructure (Weeks 3-6)"
            # Optimization: memory, thermal, queue
            elif gap.obligation_id in ["PO-01", "PO-06", "PO-08"]:
                phase = "Phase 3: Optimization (Weeks 7-10)"
            # Everything else to validation
            else:
                phase = "Phase 4: Validation (Weeks 11-13)"
            
            phases[phase]["items"].append({
                "id": gap.obligation_id,
                "name": gap.obligation_name,
                "days": gap.estimated_days,
                "points": gap.gap_points
            })
            phases[phase]["expected_score_increase"] += gap.gap_points * 0.8  # Assume 80% success
        
        return phases
    
    def _create_weekly_plan(self, phases: Dict) -> Dict:
        """Create week-by-week plan"""
        weeks = {}
        current_week = 1
        
        for phase_name, phase_data in phases.items():
            # Estimate weeks for this phase
            phase_weeks = {
                "Phase 1: Quick Wins (Weeks 1-2)": 2,
                "Phase 2: Infrastructure (Weeks 3-6)": 4,
                "Phase 3: Optimization (Weeks 7-10)": 4,
                "Phase 4: Validation (Weeks 11-13)": 3
            }[phase_name]
            
            for week_offset in range(phase_weeks):
                week_key = f"Week {current_week + week_offset}"
                weeks[week_key] = {
                    "phase": phase_name,
                    "start_date": (datetime.now() + timedelta(weeks=current_week + week_offset - 1)).strftime("%Y-%m-%d"),
                    "focus_areas": [],
                    "deliverables": []
                }
            
            # Distribute items across weeks
            items_per_week = max(1, len(phase_data["items"]) // phase_weeks)
            for i, item in enumerate(phase_data["items"]):
                week_num = current_week + (i // items_per_week)
                week_key = f"Week {min(week_num, current_week + phase_weeks - 1)}"
                
                if week_key in weeks:
                    weeks[week_key]["focus_areas"].append(item["name"])
                    weeks[week_key]["deliverables"].append(f"Complete {item['id']}: {item['name']}")
            
            current_week += phase_weeks
        
        return weeks
    
    def _create_milestones(self, phases: Dict) -> List[Dict]:
        """Define key milestones"""
        milestones = []
        cumulative_score = self.current_score
        
        for phase_name, phase_data in phases.items():
            cumulative_score += phase_data["expected_score_increase"]
            
            # Determine week based on phase
            week_map = {
                "Phase 1: Quick Wins (Weeks 1-2)": 2,
                "Phase 2: Infrastructure (Weeks 3-6)": 6,
                "Phase 3: Optimization (Weeks 7-10)": 10,
                "Phase 4: Validation (Weeks 11-13)": 13
            }
            
            milestones.append({
                "week": week_map[phase_name],
                "phase": phase_name,
                "target_score": min(cumulative_score, self.target_score),
                "deliverables": [item["name"] for item in phase_data["items"][:3]],  # Top 3
                "gate_criteria": self._get_gate_criteria(phase_name)
            })
        
        return milestones
    
    def _get_gate_criteria(self, phase_name: str) -> List[str]:
        """Get phase gate criteria"""
        criteria = {
            "Phase 1: Quick Wins (Weeks 1-2)": [
                "P-Core residency > 90%",
                "All quick wins deployed",
                "No regressions in existing tests"
            ],
            "Phase 2: Infrastructure (Weeks 3-6)": [
                "Worker pooling operational",
                "Spawn rate < 1.0/sec",
                "All infrastructure tests passing"
            ],
            "Phase 3: Optimization (Weeks 7-10)": [
                "Memory pressure < 70%",
                "Queue drain time optimized",
                "Performance benchmarks met"
            ],
            "Phase 4: Validation (Weeks 11-13)": [
                "All chaos tests passing",
                "Sovereignty score >= 9.5",
                "Production deployment complete"
            ]
        }
        return criteria.get(phase_name, [])
    
    def _identify_risks(self) -> List[Dict]:
        """Identify implementation risks"""
        return [
            {
                "risk": "Spawn tax measurement requires sudo access",
                "impact": "Medium",
                "mitigation": "Set up passwordless sudo for powermetrics or use estimation"
            },
            {
                "risk": "Worker pooling adds complexity",
                "impact": "High",
                "mitigation": "Implement gradually, extensive testing, feature flag"
            },
            {
                "risk": "P-Core enforcement may not work on all systems",
                "impact": "Low",
                "mitigation": "Graceful degradation, detect system capabilities"
            },
            {
                "risk": "Scope creep beyond 90 days",
                "impact": "Medium",
                "mitigation": "Strict prioritization, focus on 9.5 target only"
            },
            {
                "risk": "Dependencies between improvements",
                "impact": "Medium",
                "mitigation": "Clear dependency graph, phase-based approach"
            }
        ]
    
    def generate_report(self) -> str:
        """Generate human-readable roadmap report"""
        if not self.timeline:
            plan = self.generate_90_day_plan()
        else:
            plan = self.timeline
        
        if "error" in plan:
            return plan["error"]
        
        report = []
        
        report.append("=" * 80)
        report.append("SOVEREIGNTY IMPROVEMENT ROADMAP")
        report.append("=" * 80)
        report.append("")
        
        # Summary
        summary = plan["summary"]
        report.append(f"Current Score:  {summary['current_score']:.1f}/10.0")
        report.append(f"Target Score:   {summary['target_score']:.1f}/10.0")
        report.append(f"Gap:            {summary['target_score'] - summary['current_score']:.1f} points")
        report.append(f"Total Items:    {summary['total_gaps']}")
        report.append(f"Effort:         {summary['total_effort_days']} engineer-days")
        report.append(f"Timeline:       90 days ({summary['total_effort_days'] // 5} work-weeks)")
        report.append("")
        
        # Phases
        report.append("-" * 80)
        report.append("IMPLEMENTATION PHASES")
        report.append("-" * 80)
        
        for phase_name, phase_data in plan["phases"].items():
            report.append(f"\n{phase_name}")
            report.append(f"Goal: {phase_data['goals']}")
            report.append(f"Expected Score Increase: +{phase_data['expected_score_increase']:.1f} points")
            report.append(f"Items ({len(phase_data['items'])}):")
            
            for item in phase_data["items"]:
                report.append(f"  • {item['id']}: {item['name']} ({item['days']} days, +{item['points']:.1f} pts)")
        
        report.append("")
        
        # Milestones
        report.append("-" * 80)
        report.append("KEY MILESTONES")
        report.append("-" * 80)
        
        for milestone in plan["milestones"]:
            report.append(f"\nWeek {milestone['week']}: {milestone['phase']}")
            report.append(f"Target Score: {milestone['target_score']:.1f}/10.0")
            report.append("Gate Criteria:")
            for criterion in milestone["gate_criteria"]:
                report.append(f"  ✓ {criterion}")
        
        report.append("")
        
        # Risks
        report.append("-" * 80)
        report.append("RISKS & MITIGATIONS")
        report.append("-" * 80)
        
        for risk in plan["risks"]:
            report.append(f"\n⚠️  {risk['risk']}")
            report.append(f"   Impact: {risk['impact']}")
            report.append(f"   Mitigation: {risk['mitigation']}")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def export_json(self, filename: str = "sovereignty_roadmap.json"):
        """Export roadmap to JSON file"""
        if not self.timeline:
            self.generate_90_day_plan()
        
        with open(filename, 'w') as f:
            json.dump(self.timeline, f, indent=2)
        
        logger.info(f"Roadmap exported to {filename}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Example usage
    roadmap = SovereigntyRoadmap(current_score=8.8, target_score=9.6)
    
    # Simulate some gaps (in real use, these come from proof_engine.results)
    from telemetry_sovereignty_v2 import ProofObligation, ProofResult, ProofStatus
    
    mock_results = {
        "PO-04": ProofResult(
            obligation=ProofObligation(
                id="PO-04",
                name="P-Core Residency",
                description="M1 P-core usage",
                measure_func=lambda: (50.0, "%"),
                threshold_min=95.0,
                weight=0.12
            ),
            status=ProofStatus.FAIL,
            value=50.0,
            unit="%",
            score_contrib=0.0,
            evidence=[]
        ),
        "PO-06": ProofResult(
            obligation=ProofObligation(
                id="PO-06",
                name="Memory Pressure",
                description="Memory usage",
                measure_func=lambda: (0.78, "ratio"),
                threshold_max=0.8,
                weight=0.08
            ),
            status=ProofStatus.WARN,
            value=0.78,
            unit="ratio",
            score_contrib=0.08,
            evidence=[]
        )
    }
    
    gaps = roadmap.analyze_gaps(mock_results)
    plan = roadmap.generate_90_day_plan()  # Generate plan before report
    
    print(roadmap.generate_report())
    
    # Export
    roadmap.export_json("data/sovereignty_roadmap.json")
    print("\n✅ Roadmap generated and exported!")
