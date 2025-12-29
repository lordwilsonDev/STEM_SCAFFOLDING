#!/usr/bin/env python3
"""
STEM SCAFFOLDING CLI
Quick runner for scaffolding new systems
"""

import sys
from core.stem_scaffolder import StemScaffolder

def main():
    if len(sys.argv) < 2:
        print("🔥 STEM SCAFFOLDING - System Builder CLI")
        print("\nUsage:")
        print("  python3 scaffold.py 'your goal here'")
        print("\nExamples:")
        print("  python3 scaffold.py 'Build an AI agent that monitors stocks'")
        print("  python3 scaffold.py 'Create a voice-controlled home automation system'")
        print("  python3 scaffold.py 'Generate a research paper analyzer'")
        sys.exit(0)
    
    goal = " ".join(sys.argv[1:])
    
    print(f"\n{'='*60}")
    print("🚀 STEM SCAFFOLDING v1.0")
    print(f"{'='*60}\n")
    
    scaffolder = StemScaffolder()
    result = scaffolder.scaffold_system(goal)
    
    print("\n" + "="*60)
    print("📦 BUILD PLAN SUMMARY")
    print("="*60)
    print(f"\n✨ Goal: {result['goal']}")
    print(f"📊 Axioms: {len(result['axioms'])}")
    print(f"🔄 Inverted Paradigms: {len(result['inverted_paradigms'])}")
    print(f"🧠 Self-Aware: {'Yes' if result['self_aware'] else 'No'}")
    print(f"⏱️  Build Time: {result['build_plan']['total_duration']}")
    
    print(f"\n🔧 BUILD STEPS:")
    for step in result['build_plan']['steps']:
        print(f"   {step['phase']}. {step['action']}")
        print(f"      Command: {step['command']}")
        print(f"      Duration: {step['duration']}")
    
    print(f"\n📁 Output: {result['build_plan']['output']}")
    print(f"\n{'='*60}")
    print("✅ System architecture ready!")
    print("='*60}\n")
    
    # Save results
    import json
    with open(f"scaffold_output_{hash(goal) % 10000}.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"💾 Full results saved to: scaffold_output_{hash(goal) % 10000}.json\n")

if __name__ == "__main__":
    main()
