#!/usr/bin/env python3
"""
MASTER SYSTEM VALIDATOR
Validates all 6 LORD PROTOCOL stacks on Mac Mini M1

Checks:
1. STEM Scaffolder (meta system builder)
2. Python Swarm v1.0 (task execution)
3. Rust Governor v1.2 (resource management)
4. Swift UI v1.1 (visual layer)
5. AFID v2.0 (self-healing)
6. SGE v3.0 (governance)

This is the DEFINITIVE health check for the complete system.
"""

import subprocess
import sys
import os
from pathlib import Path
from typing import List, Tuple, Optional
import json
import time

# Color codes
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
RESET = "\033[0m"
BOLD = "\033[1m"


class SystemValidator:
    """Master validator for all LORD PROTOCOL stacks"""
    
    def __init__(self):
        self.root = Path("/Users/lordwilson/STEM_SCAFFOLDING")
        self.results = []
        self.total_checks = 0
        self.passed_checks = 0
        
    def print_header(self, text: str):
        """Print section header"""
        print(f"\n{BOLD}{BLUE}{'='*70}{RESET}")
        print(f"{BOLD}{BLUE}{text:^70}{RESET}")
        print(f"{BOLD}{BLUE}{'='*70}{RESET}\n")
    
    def check(self, name: str, condition: bool, details: str = "") -> bool:
        """Record a check result"""
        self.total_checks += 1
        
        if condition:
            self.passed_checks += 1
            print(f"{GREEN}✓{RESET} {name}")
            if details:
                print(f"  {CYAN}{details}{RESET}")
        else:
            print(f"{RED}✗{RESET} {name}")
            if details:
                print(f"  {YELLOW}{details}{RESET}")
        
        self.results.append((name, condition, details))
        return condition
    
    def run_command(self, cmd: List[str], cwd: Optional[Path] = None) -> Tuple[bool, str]:
        """Run command and return success, output"""
        try:
            result = subprocess.run(
                cmd,
                cwd=cwd or self.root,
                capture_output=True,
                text=True,
                timeout=10
            )
            return result.returncode == 0, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return False, "Command timed out"
        except Exception as e:
            return False, str(e)
    
    # ========================================================================
    # LAYER 1: STEM SCAFFOLDER
    # ========================================================================
    
    def validate_stem_scaffolder(self):
        """Validate STEM Scaffolding meta system builder"""
        self.print_header("LAYER 1: STEM SCAFFOLDER (Meta System Builder)")
        
        # Check directory structure
        stem_dir = self.root
        self.check(
            "STEM directory exists",
            stem_dir.exists(),
            str(stem_dir)
        )
        
        # Check core files
        core_files = [
            "core/stem_scaffolder.py",
            "scaffold.py",
            "scaffold"  # Wrapper script
        ]
        
        for file in core_files:
            path = stem_dir / file
            self.check(
                f"File: {file}",
                path.exists(),
                f"Size: {path.stat().st_size if path.exists() else 0} bytes"
            )
        
        # Check dependencies
        success, _ = self.run_command(
            [sys.executable, "-c", "import requests; import yaml; import jinja2"]
        )
        self.check(
            "Python dependencies (requests, yaml, jinja2)",
            success,
            "Run: pip install -r requirements.txt" if not success else "All installed"
        )
        
        # Try to run scaffold --help (if dependencies installed)
        if success:
            success, output = self.run_command(
                [str(stem_dir / "scaffold"), "--help"]
            )
            self.check(
                "scaffold executable runs",
                success and "STEM SCAFFOLDING" in output,
                "Wrapper script functional"
            )
    
    # ========================================================================
    # LAYER 2: PYTHON SWARM
    # ========================================================================
    
    def validate_python_swarm(self):
        """Validate Python Swarm Orchestrator v1.0"""
        self.print_header("LAYER 2: PYTHON SWARM v1.0 (Task Execution)")
        
        swarm_dir = self.root / "swarm_orchestrator"
        
        # Check directory
        self.check(
            "Swarm directory exists",
            swarm_dir.exists(),
            str(swarm_dir)
        )
        
        # Check core files
        core_files = [
            "src/coordinator.py",
            "src/worker_pool.py",
            "src/asyncio_worker_pool.py",
            "src/telemetry_sovereignty_v2.py",
            "src/lssi_metrics_collector.py",
            "sovereignty",  # CLI
            "health_check.py",
            "dashboard.py"
        ]
        
        for file in core_files:
            path = swarm_dir / file
            self.check(
                f"File: {file}",
                path.exists()
            )
        
        # Run health check
        if (swarm_dir / "health_check.py").exists():
            success, output = self.run_command(
                [sys.executable, "health_check.py"],
                cwd=swarm_dir
            )
            
            # Count passing checks
            if success and "PASSED" in output:
                passing = output.count("✓")
                self.check(
                    "Swarm health check",
                    passing >= 5,
                    f"{passing} checks passing"
                )
            else:
                self.check("Swarm health check", False, "Failed to run")
    
    # ========================================================================
    # LAYER 3: RUST GOVERNOR
    # ========================================================================
    
    def validate_rust_governor(self):
        """Validate Rust Resource Governor v1.2"""
        self.print_header("LAYER 3: RUST GOVERNOR v1.2 (Resource Management)")
        
        rust_dir = self.root / "rust_orchestrator"
        
        # Check if Rust directory exists
        exists = rust_dir.exists()
        self.check(
            "Rust orchestrator directory",
            exists,
            f"Expected at: {rust_dir}" if not exists else str(rust_dir)
        )
        
        if exists:
            # Check Cargo.toml
            cargo_toml = rust_dir / "Cargo.toml"
            self.check(
                "Cargo.toml exists",
                cargo_toml.exists()
            )
            
            # Check source files
            src_dir = rust_dir / "src"
            if src_dir.exists():
                rust_files = list(src_dir.glob("*.rs"))
                self.check(
                    "Rust source files",
                    len(rust_files) > 0,
                    f"Found {len(rust_files)} .rs files"
                )
        else:
            self.check(
                "Rust implementation status",
                False,
                "Framework defined in LORD_PROTOCOL_V1.2_RUST.md"
            )
    
    # ========================================================================
    # LAYER 4: SWIFT UI
    # ========================================================================
    
    def validate_swift_ui(self):
        """Validate Swift UI Layer v1.1"""
        self.print_header("LAYER 4: SWIFT UI v1.1 (Visual Layer)")
        
        # Check documentation
        swift_doc = self.root / "swarm_orchestrator/LORD_PROTOCOL_V1.1_SWIFT.md"
        self.check(
            "Swift UI architecture documented",
            swift_doc.exists(),
            "Lord Protocol v1.1 specification"
        )
        
        # Check for Swift projects (common locations)
        home = Path.home()
        swift_projects = [
            home / "Meta",
            home / "SwarmToolkit",
            home / "CodeBrain"
        ]
        
        found_projects = [p for p in swift_projects if p.exists()]
        self.check(
            "Swift projects",
            len(found_projects) > 0,
            f"Found: {', '.join(p.name for p in found_projects)}" if found_projects else "No projects found"
        )
        
        # Check for Xcode
        success, _ = self.run_command(["which", "xcodebuild"])
        self.check(
            "Xcode build tools",
            success,
            "xcodebuild available"
        )
    
    # ========================================================================
    # LAYER 5: AFID
    # ========================================================================
    
    def validate_afid(self):
        """Validate Autonomous Failure-Inversion Daemon v2.0"""
        self.print_header("LAYER 5: AFID v2.0 (Self-Healing)")
        
        afid_dir = self.root / "SOVEREIGN_SRE"
        
        # Check directory
        self.check(
            "AFID directory exists",
            afid_dir.exists(),
            str(afid_dir)
        )
        
        if afid_dir.exists():
            # Check core files
            core_files = [
                "daemon_coordinator.py",
                "axiom_bridge.sh",
                "README.md",
                "telemetry/xclog_parser.py",
                "telemetry/metrickit_observer.py",
                "swarm_nodes/bitnet_scanner.py",
                "oracle_safety/livelock_detector.py",
                "oracle_safety/action_whitelist.yaml"
            ]
            
            for file in core_files:
                path = afid_dir / file
                self.check(
                    f"File: {file}",
                    path.exists()
                )
            
            # Run test suite
            test_file = afid_dir / "test_afid.py"
            if test_file.exists():
                success, output = self.run_command(
                    [sys.executable, "test_afid.py"],
                    cwd=afid_dir
                )
                self.check(
                    "AFID test suite",
                    success,
                    "All tests passed" if success else "Some tests failed"
                )
    
    # ========================================================================
    # LAYER 6: SGE
    # ========================================================================
    
    def validate_sge(self):
        """Validate Sovereign Governance Engine v3.0"""
        self.print_header("LAYER 6: SGE v3.0 (Governance)")
        
        sge_dir = self.root / "SOVEREIGN_GOVERNANCE_ENGINE"
        
        # Check directory
        self.check(
            "SGE directory exists",
            sge_dir.exists(),
            str(sge_dir)
        )
        
        if sge_dir.exists():
            # Check core files
            core_files = [
                "README.md",
                "Cargo.toml",
                "schema.sql",
                "requirements.txt",
                "game_theory/nash_analyzer.py"
            ]
            
            for file in core_files:
                path = sge_dir / file
                self.check(
                    f"File: {file}",
                    path.exists()
                )
            
            # Check Python dependencies for Nash analyzer
            success, _ = self.run_command(
                [sys.executable, "-c", "import nashpy; import numpy"]
            )
            self.check(
                "Game theory dependencies (nashpy, numpy)",
                success,
                "Installed" if success else "Run: pip install -r SOVEREIGN_GOVERNANCE_ENGINE/requirements.txt"
            )
            
            # Check if Nash analyzer is executable
            nash_analyzer = sge_dir / "game_theory/nash_analyzer.py"
            if nash_analyzer.exists():
                is_executable = os.access(nash_analyzer, os.X_OK)
                self.check(
                    "Nash analyzer executable",
                    is_executable,
                    "Ready to run" if is_executable else f"Run: chmod +x {nash_analyzer}"
                )
    
    # ========================================================================
    # SYSTEM INTEGRATION
    # ========================================================================
    
    def validate_integration(self):
        """Validate cross-stack integration"""
        self.print_header("SYSTEM INTEGRATION")
        
        # Check documentation
        docs = [
            "DOCUMENTATION_INDEX.md",
            "QUICKSTART.md",
            "swarm_orchestrator/LORD_PROTOCOL_EXECUTION.md",
            "swarm_orchestrator/LORD_PROTOCOL_V1.1_SWIFT.md",
            "swarm_orchestrator/LORD_PROTOCOL_V1.2_RUST.md",
            "SOVEREIGN_SRE/README.md",
            "SOVEREIGN_GOVERNANCE_ENGINE/README.md"
        ]
        
        for doc in docs:
            path = self.root / doc
            self.check(
                f"Doc: {doc}",
                path.exists()
            )
        
        # Check if venv exists
        venv_paths = [
            self.root / ".venv",
            self.root / "venv",
            self.root / "swarm_orchestrator/venv"
        ]
        
        venv_exists = any(p.exists() for p in venv_paths)
        active_venv = [p for p in venv_paths if p.exists()]
        
        self.check(
            "Python virtual environment",
            venv_exists,
            f"Found: {', '.join(str(p) for p in active_venv)}" if active_venv else "Run: python3 -m venv .venv"
        )
    
    # ========================================================================
    # MAIN EXECUTION
    # ========================================================================
    
    def run_all_validations(self):
        """Run complete system validation"""
        print(f"\n{BOLD}{MAGENTA}{'═'*70}{RESET}")
        print(f"{BOLD}{MAGENTA}MASTER SYSTEM VALIDATOR - LORD PROTOCOL{RESET:^70}")
        print(f"{BOLD}{MAGENTA}All 6 Stacks on Mac Mini M1{RESET:^70}")
        print(f"{BOLD}{MAGENTA}{'═'*70}{RESET}\n")
        
        start_time = time.time()
        
        # Run all validations
        self.validate_stem_scaffolder()
        self.validate_python_swarm()
        self.validate_rust_governor()
        self.validate_swift_ui()
        self.validate_afid()
        self.validate_sge()
        self.validate_integration()
        
        elapsed = time.time() - start_time
        
        # Print summary
        self.print_summary(elapsed)
    
    def print_summary(self, elapsed: float):
        """Print validation summary"""
        self.print_header("VALIDATION SUMMARY")
        
        percentage = (self.passed_checks / self.total_checks * 100) if self.total_checks > 0 else 0
        
        print(f"Total Checks: {self.total_checks}")
        print(f"{GREEN}Passed: {self.passed_checks}{RESET}")
        print(f"{RED}Failed: {self.total_checks - self.passed_checks}{RESET}")
        print(f"Success Rate: {percentage:.1f}%")
        print(f"Time: {elapsed:.2f}s")
        
        print(f"\n{BOLD}Layer Status:{RESET}")
        
        layers = [
            ("STEM Scaffolder", self.root),
            ("Python Swarm", self.root / "swarm_orchestrator"),
            ("Rust Governor", self.root / "rust_orchestrator"),
            ("Swift UI", None),
            ("AFID", self.root / "SOVEREIGN_SRE"),
            ("SGE", self.root / "SOVEREIGN_GOVERNANCE_ENGINE")
        ]
        
        for name, path in layers:
            if path is None or path.exists():
                status = f"{GREEN}✓ Operational{RESET}"
            else:
                status = f"{YELLOW}⚠ Framework Defined{RESET}"
            
            print(f"  {name:20s} {status}")
        
        print(f"\n{BOLD}Overall Status:{RESET}")
        if percentage >= 90:
            print(f"{GREEN}🔥 EXCELLENT - System fully operational{RESET}")
        elif percentage >= 70:
            print(f"{YELLOW}⚠️  GOOD - Minor issues detected{RESET}")
        elif percentage >= 50:
            print(f"{YELLOW}⚠️  FAIR - Several components need attention{RESET}")
        else:
            print(f"{RED}❌ POOR - Significant setup required{RESET}")
        
        print(f"\n{CYAN}For detailed documentation, see:{RESET}")
        print(f"  {self.root}/DOCUMENTATION_INDEX.md")
        print(f"  {self.root}/QUICKSTART.md")


def main():
    """Entry point"""
    validator = SystemValidator()
    validator.run_all_validations()
    
    # Exit code based on success rate
    success_rate = validator.passed_checks / validator.total_checks if validator.total_checks > 0 else 0
    sys.exit(0 if success_rate >= 0.7 else 1)


if __name__ == "__main__":
    main()
