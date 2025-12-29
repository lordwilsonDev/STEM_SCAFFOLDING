#!/usr/bin/env python3
"""
==============================================================================
STEM SCAFFOLDING - The System-Builder Generator
==============================================================================
Lord Protocol v1.0 - Principal Engineering (L8)

STEM = Structured Template Engine for Meta-systems

This is the recursive tool that generates specialized versions of the
Sovereign Stack. Instead of building ONE system, we build the GENERATOR
that allows teams to create their own:

- Security-Inverted Meta
- Performance-Inverted Meta
- Privacy-Inverted Meta
- Enterprise-Inverted Meta

The 12-Layer Blueprint becomes a set of YAML Stencils that agents
invoke via simple nouns:

    stem generate --stencil security --name SecureFortress
    stem generate --stencil performance --name SpeedDemon

This is the transition from Staff (L6) to Principal (L8) engineering:
Making others "right without thinking as hard."

==============================================================================
"""

import os
import sys
import json
import yaml
import shutil
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime
from string import Template
import hashlib

# =============================================================================
# CONFIGURATION
# =============================================================================

STEM_ROOT = Path.home() / "STEM_SCAFFOLDING"
STENCILS_DIR = STEM_ROOT / "STEM_STENCILS"
GENERATED_DIR = STEM_ROOT / "STEM_GENERATED"

STENCILS_DIR.mkdir(parents=True, exist_ok=True)
GENERATED_DIR.mkdir(parents=True, exist_ok=True)

# =============================================================================
# THE 12-LAYER STENCIL DEFINITION
# =============================================================================

BASE_12_LAYER_STRUCTURE = {
    "Layer_01_Perception": {
        "subdirs": ["vision", "audio", "haptic", "sensors", "embeddings"],
        "files": ["__init__.py", "README.md"],
        "purpose": "Input processing and embedding generation"
    },
    "Layer_02_Substrate": {
        "subdirs": ["filesystem", "memory", "thermal", "network", "hardware"],
        "files": ["__init__.py", "substrate_monitor.py"],
        "purpose": "Hardware and OS interface"
    },
    "Layer_03_Inversion": {
        "subdirs": ["axioms", "patterns", "transforms", "reversals"],
        "files": ["__init__.py", "axiom_library.py"],
        "purpose": "Pattern transformation and axiom inversion"
    },
    "Layer_04_Synthesis": {
        "subdirs": ["generators", "validators", "emitters", "templates"],
        "files": ["__init__.py", "code_generator.py"],
        "purpose": "Code and artifact generation"
    },
    "Layer_05_CodeBrain": {
        "subdirs": ["models", "cache", "inference", "prompts"],
        "files": ["__init__.py", "codebrain_server.py"],
        "purpose": "LLM inference and reasoning"
    },
    "Layer_06_Guardian": {
        "subdirs": ["safety", "filters", "policies", "boundaries"],
        "files": ["__init__.py", "guardian_filter.py"],
        "purpose": "Safety and content filtering"
    },
    "Layer_07_Oracle": {
        "subdirs": ["predictions", "belief_state", "knowledge", "prophecy"],
        "files": ["__init__.py", "oracle127.py"],
        "purpose": "Predictive forecasting and knowledge management"
    },
    "Layer_08_Swarm": {
        "subdirs": ["workers", "coordinator", "mesh", "gossip"],
        "files": ["__init__.py", "swarm_coordinator.py"],
        "purpose": "Distributed agent coordination"
    },
    "Layer_09_Love": {
        "subdirs": ["ethics", "boundaries", "consent", "values"],
        "files": ["__init__.py", "ethics_engine.py"],
        "purpose": "Ethical reasoning and value alignment"
    },
    "Layer_10_Memory": {
        "subdirs": ["episodic", "semantic", "procedural", "retrieval"],
        "files": ["__init__.py", "memory_store.py"],
        "purpose": "Long-term knowledge storage and retrieval"
    },
    "Layer_11_Dreams": {
        "subdirs": ["idle_learning", "pattern_synthesis", "precompute", "insights"],
        "files": ["__init__.py", "dream_mode.py"],
        "purpose": "Background learning and pattern discovery"
    },
    "Layer_12_Sovereignty": {
        "subdirs": ["identity", "autonomy", "self_repair", "evolution"],
        "files": ["__init__.py", "dialectical_engine.py", "rgdp.py"],
        "purpose": "Self-governance and autonomous evolution"
    }
}

# =============================================================================
# STENCIL VARIATIONS
# =============================================================================

@dataclass
class StencilVariation:
    """A specialized variation of the base 12-layer structure."""
    name: str
    description: str
    emphasis: List[str]  # Layers to enhance
    suppress: List[str]  # Layers to minimize
    additional_files: Dict[str, str]  # Additional files to generate
    environment_vars: Dict[str, str]
    dependencies: List[str]

STENCIL_VARIATIONS = {
    "security": StencilVariation(
        name="Security-Inverted",
        description="Maximum security posture with enhanced Guardian and Love layers",
        emphasis=["Layer_06_Guardian", "Layer_09_Love"],
        suppress=["Layer_11_Dreams"],  # No background processes that could leak data
        additional_files={
            "security_hardening.py": "# Security hardening utilities",
            "audit_log.py": "# Comprehensive audit logging",
            "encryption_layer.py": "# At-rest and in-transit encryption"
        },
        environment_vars={
            "SECURITY_MODE": "paranoid",
            "ENCRYPTION_REQUIRED": "true",
            "TELEMETRY_DISABLED": "true"
        },
        dependencies=["cryptography", "pyotp", "argon2-cffi"]
    ),
    
    "performance": StencilVariation(
        name="Performance-Inverted",
        description="Maximum speed with aggressive caching and minimal safety overhead",
        emphasis=["Layer_02_Substrate", "Layer_05_CodeBrain"],
        suppress=["Layer_06_Guardian"],  # Minimal safety checks for speed
        additional_files={
            "hot_path_optimizer.py": "# Critical path optimization",
            "memory_pool.py": "# Pre-allocated memory pools",
            "amx_bridge.py": "# Apple AMX acceleration"
        },
        environment_vars={
            "PERFORMANCE_MODE": "aggressive",
            "CACHE_SIZE_MB": "4096",
            "SKIP_VALIDATION": "true"
        },
        dependencies=["cython", "numba", "accelerate"]
    ),
    
    "privacy": StencilVariation(
        name="Privacy-Inverted",
        description="Zero data leakage with local-only processing",
        emphasis=["Layer_06_Guardian", "Layer_10_Memory"],
        suppress=["Layer_08_Swarm"],  # No distributed processing
        additional_files={
            "data_sanitizer.py": "# PII removal utilities",
            "local_only_inference.py": "# Guaranteed local processing",
            "ephemeral_cache.py": "# Self-destructing caches"
        },
        environment_vars={
            "PRIVACY_MODE": "strict",
            "NO_TELEMETRY": "true",
            "LOCAL_ONLY": "true",
            "DATA_RETENTION_SECONDS": "3600"
        },
        dependencies=["presidio-analyzer", "scrubadub"]
    ),
    
    "enterprise": StencilVariation(
        name="Enterprise-Inverted",
        description="Enterprise-ready with SSO, audit trails, and multi-tenancy",
        emphasis=["Layer_06_Guardian", "Layer_07_Oracle", "Layer_10_Memory"],
        suppress=[],
        additional_files={
            "sso_integration.py": "# SAML/OIDC integration",
            "multi_tenant_store.py": "# Tenant isolation",
            "compliance_reporter.py": "# SOC2/HIPAA compliance reports",
            "rbac_engine.py": "# Role-based access control"
        },
        environment_vars={
            "ENTERPRISE_MODE": "true",
            "AUDIT_LEVEL": "verbose",
            "MULTI_TENANT": "true"
        },
        dependencies=["python-saml", "pyotp", "python-ldap"]
    ),
    
    "minimal": StencilVariation(
        name="Minimal Core",
        description="Smallest possible footprint for edge deployment",
        emphasis=["Layer_02_Substrate", "Layer_05_CodeBrain"],
        suppress=["Layer_07_Oracle", "Layer_08_Swarm", "Layer_11_Dreams"],
        additional_files={
            "edge_optimizer.py": "# Edge deployment utilities"
        },
        environment_vars={
            "MINIMAL_MODE": "true",
            "MAX_MEMORY_MB": "512"
        },
        dependencies=[]  # Minimal dependencies
    ),
    
    "research": StencilVariation(
        name="Research-Inverted",
        description="Maximum observability for ML research and experimentation",
        emphasis=["Layer_07_Oracle", "Layer_11_Dreams", "Layer_10_Memory"],
        suppress=[],
        additional_files={
            "experiment_tracker.py": "# MLflow/W&B integration",
            "ablation_runner.py": "# Automated ablation studies",
            "hypothesis_tester.py": "# Statistical testing utilities"
        },
        environment_vars={
            "RESEARCH_MODE": "true",
            "LOG_EVERYTHING": "true",
            "REPRODUCIBILITY_SEED": "42"
        },
        dependencies=["mlflow", "wandb", "scipy", "statsmodels"]
    )
}

# =============================================================================
# THE STEM GENERATOR
# =============================================================================

class STEMGenerator:
    """
    The System-Builder Generator.
    
    Generates complete 12-layer systems from stencils.
    """
    
    def __init__(self):
        self.generated_systems: List[Dict] = []
    
    def list_stencils(self) -> List[str]:
        """List available stencils."""
        return list(STENCIL_VARIATIONS.keys())
    
    def get_stencil_info(self, stencil_name: str) -> Optional[StencilVariation]:
        """Get information about a stencil."""
        return STENCIL_VARIATIONS.get(stencil_name)
    
    def generate(
        self,
        stencil_name: str,
        system_name: str,
        output_dir: Path = None,
        custom_overrides: Dict = None
    ) -> Path:
        """
        Generate a complete 12-layer system from a stencil.
        
        Args:
            stencil_name: Name of the stencil to use
            system_name: Name for the generated system
            output_dir: Where to generate (defaults to GENERATED_DIR)
            custom_overrides: Custom configuration overrides
        
        Returns:
            Path to the generated system
        """
        if stencil_name not in STENCIL_VARIATIONS:
            raise ValueError(f"Unknown stencil: {stencil_name}. Available: {self.list_stencils()}")
        
        variation = STENCIL_VARIATIONS[stencil_name]
        output_dir = output_dir or GENERATED_DIR
        
        system_path = output_dir / system_name
        system_path.mkdir(parents=True, exist_ok=True)
        
        print(f"🔧 Generating {variation.name} system: {system_name}")
        print(f"   Emphasis: {', '.join(variation.emphasis)}")
        print(f"   Output: {system_path}")
        
        # Generate each layer
        for layer_name, layer_config in BASE_12_LAYER_STRUCTURE.items():
            self._generate_layer(
                system_path=system_path,
                layer_name=layer_name,
                layer_config=layer_config,
                variation=variation,
                system_name=system_name
            )
        
        # Generate additional variation-specific files
        self._generate_additional_files(system_path, variation)
        
        # Generate configuration files
        self._generate_config_files(system_path, variation, system_name)
        
        # Generate boot script
        self._generate_boot_script(system_path, system_name, variation)
        
        # Record generation
        self.generated_systems.append({
            "name": system_name,
            "stencil": stencil_name,
            "path": str(system_path),
            "generated_at": datetime.now().isoformat()
        })
        
        print(f"✅ System generated: {system_path}")
        return system_path
    
    def _generate_layer(
        self,
        system_path: Path,
        layer_name: str,
        layer_config: Dict,
        variation: StencilVariation,
        system_name: str
    ):
        """Generate a single layer."""
        layer_path = system_path / layer_name
        layer_path.mkdir(exist_ok=True)
        
        # Create subdirectories
        for subdir in layer_config["subdirs"]:
            (layer_path / subdir).mkdir(exist_ok=True)
        
        # Create base files
        for filename in layer_config["files"]:
            file_path = layer_path / filename
            
            if filename == "__init__.py":
                content = f'''"""
{layer_name} - {layer_config["purpose"]}
Generated by STEM for {system_name}
"""

__version__ = "1.0.0"
'''
            elif filename == "README.md":
                # Check if emphasized or suppressed
                if layer_name in variation.emphasis:
                    status = "🔥 ENHANCED"
                elif layer_name in variation.suppress:
                    status = "⚠️ MINIMAL"
                else:
                    status = "📦 STANDARD"
                
                content = f'''# {layer_name}

{status}

## Purpose
{layer_config["purpose"]}

## Configuration
- Stencil: {variation.name}
- System: {system_name}

## Subdirectories
{chr(10).join(f"- `{s}/`" for s in layer_config["subdirs"])}
'''
            else:
                # Generate placeholder implementation
                module_name = filename.replace(".py", "")
                content = f'''"""
{module_name} - Auto-generated module
System: {system_name}
Layer: {layer_name}
"""

class {module_name.title().replace("_", "")}:
    """Auto-generated class for {layer_name}."""
    
    def __init__(self):
        self.layer = "{layer_name}"
        self.system = "{system_name}"
    
    def initialize(self):
        """Initialize the module."""
        print(f"Initializing {{self.layer}} for {{self.system}}")
        return True
'''
            
            file_path.write_text(content)
    
    def _generate_additional_files(self, system_path: Path, variation: StencilVariation):
        """Generate variation-specific additional files."""
        utils_dir = system_path / "utils"
        utils_dir.mkdir(exist_ok=True)
        
        for filename, content_stub in variation.additional_files.items():
            file_path = utils_dir / filename
            content = f'''"""
{filename} - {variation.name} Specific
Generated by STEM
"""

{content_stub}

# TODO: Implement {filename.replace(".py", "")} logic
'''
            file_path.write_text(content)
    
    def _generate_config_files(
        self,
        system_path: Path,
        variation: StencilVariation,
        system_name: str
    ):
        """Generate configuration files."""
        config_dir = system_path / "config"
        config_dir.mkdir(exist_ok=True)
        
        # Environment file
        env_content = "# Generated environment configuration\n"
        for key, value in variation.environment_vars.items():
            env_content += f"{key}={value}\n"
        (config_dir / ".env").write_text(env_content)
        
        # YAML configuration
        config = {
            "system": {
                "name": system_name,
                "stencil": variation.name,
                "generated_at": datetime.now().isoformat()
            },
            "layers": {
                "emphasized": variation.emphasis,
                "suppressed": variation.suppress
            },
            "environment": variation.environment_vars,
            "dependencies": variation.dependencies
        }
        (config_dir / "system_config.yaml").write_text(yaml.dump(config, default_flow_style=False))
        
        # Requirements.txt
        requirements = ["pyyaml", "python-dotenv"] + variation.dependencies
        (system_path / "requirements.txt").write_text("\n".join(requirements))
    
    def _generate_boot_script(
        self,
        system_path: Path,
        system_name: str,
        variation: StencilVariation
    ):
        """Generate a boot script for the system."""
        script_content = f'''#!/bin/bash
# ============================================================================
# {system_name} - Boot Script
# Generated by STEM Scaffolding
# Stencil: {variation.name}
# ============================================================================

set -e

SYSTEM_ROOT="$(cd "$(dirname "${{BASH_SOURCE[0]}}")" && pwd)"

echo "🚀 Booting {system_name} ({variation.name})"
echo ""

# Load environment
if [ -f "$SYSTEM_ROOT/config/.env" ]; then
    export $(cat "$SYSTEM_ROOT/config/.env" | xargs)
fi

# Initialize emphasized layers first
{chr(10).join(f'echo "  Initializing {layer}..."' for layer in variation.emphasis)}

# Suppress minimized layers
{chr(10).join(f'echo "  Skipping {layer} (suppressed)"' for layer in variation.suppress)}

echo ""
echo "✅ {system_name} is operational"
'''
        
        boot_path = system_path / "boot.sh"
        boot_path.write_text(script_content)
        boot_path.chmod(0o755)

# =============================================================================
# YAML STENCIL EXPORTER
# =============================================================================

def export_stencils_to_yaml():
    """Export all stencils to YAML files for agent invocation."""
    for name, variation in STENCIL_VARIATIONS.items():
        stencil_file = STENCILS_DIR / f"{name}.stencil.yaml"
        
        stencil_data = {
            "stencil": {
                "name": variation.name,
                "id": name,
                "description": variation.description
            },
            "layers": {
                "emphasis": variation.emphasis,
                "suppress": variation.suppress
            },
            "files": variation.additional_files,
            "environment": variation.environment_vars,
            "dependencies": variation.dependencies,
            "invocation": {
                "command": f"stem generate --stencil {name} --name <system_name>",
                "shorthand": name
            }
        }
        
        stencil_file.write_text(yaml.dump(stencil_data, default_flow_style=False))
    
    print(f"✅ Exported {len(STENCIL_VARIATIONS)} stencils to {STENCILS_DIR}")

# =============================================================================
# CLI
# =============================================================================

def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="STEM - Structured Template Engine for Meta-systems",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  stem list                           # List available stencils
  stem info security                  # Get stencil details
  stem generate --stencil security --name SecureApp
  stem export                         # Export stencils to YAML
"""
    )
    
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # List command
    subparsers.add_parser("list", help="List available stencils")
    
    # Info command
    info_parser = subparsers.add_parser("info", help="Get stencil information")
    info_parser.add_argument("stencil", help="Stencil name")
    
    # Generate command
    gen_parser = subparsers.add_parser("generate", help="Generate a system")
    gen_parser.add_argument("--stencil", "-s", required=True, help="Stencil to use")
    gen_parser.add_argument("--name", "-n", required=True, help="System name")
    gen_parser.add_argument("--output", "-o", help="Output directory")
    
    # Export command
    subparsers.add_parser("export", help="Export stencils to YAML")
    
    args = parser.parse_args()
    generator = STEMGenerator()
    
    if args.command == "list":
        print("\n📋 Available STEM Stencils:\n")
        for name in generator.list_stencils():
            info = generator.get_stencil_info(name)
            print(f"  {name:15} - {info.description}")
        print()
    
    elif args.command == "info":
        info = generator.get_stencil_info(args.stencil)
        if not info:
            print(f"❌ Unknown stencil: {args.stencil}")
            return
        
        print(f"\n📦 Stencil: {info.name}\n")
        print(f"Description: {info.description}")
        print(f"\nEmphasized Layers:")
        for layer in info.emphasis:
            print(f"  🔥 {layer}")
        print(f"\nSuppressed Layers:")
        for layer in info.suppress:
            print(f"  ⚠️  {layer}")
        print(f"\nDependencies: {', '.join(info.dependencies) or 'None'}")
        print()
    
    elif args.command == "generate":
        output = Path(args.output) if args.output else None
        generator.generate(args.stencil, args.name, output)
    
    elif args.command == "export":
        export_stencils_to_yaml()

if __name__ == "__main__":
    main()
