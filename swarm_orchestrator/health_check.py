#!/usr/bin/env python3
"""
Health Check Script - Quick system validation
Run this anytime to verify system is operational
"""

import sys
import os
import sqlite3
import subprocess
from pathlib import Path

def check_python_version():
    """Verify Python 3.9+"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 9:
        print("✅ Python version:", f"{version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print("❌ Python version too old:", f"{version.major}.{version.minor}")
        print("   Required: Python 3.9+")
        return False

def check_dependencies():
    """Verify critical imports"""
    print("\n📦 Checking dependencies...")
    required = [
        ("psutil", "System metrics"),
        ("asyncio", "Async support"),
        ("sqlite3", "Database"),
        ("pathlib", "File paths"),
    ]
    
    all_ok = True
    for module, description in required:
        try:
            __import__(module)
            print(f"  ✅ {module:15s} - {description}")
        except ImportError:
            print(f"  ❌ {module:15s} - MISSING")
            all_ok = False
    
    return all_ok

def check_databases():
    """Verify databases are accessible"""
    print("\n💾 Checking databases...")
    
    db_path = Path("data/lssi_metrics.db")
    if db_path.exists():
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            conn.close()
            
            print(f"  ✅ Metrics database: {len(tables)} tables")
            return True
        except Exception as e:
            print(f"  ❌ Metrics database corrupted: {e}")
            return False
    else:
        print(f"  ⚠️  Metrics database not found (will be created on first run)")
        return True

def check_scripts():
    """Verify critical scripts exist and are executable"""
    print("\n📝 Checking scripts...")
    
    scripts = [
        "sovereignty",
        "lord_protocol_genesis.sh",
        "deploy_asitop.sh",
        "dashboard.py",
    ]
    
    all_ok = True
    for script in scripts:
        path = Path(script)
        if path.exists():
            if os.access(path, os.X_OK):
                print(f"  ✅ {script:30s} - executable")
            else:
                print(f"  ⚠️  {script:30s} - exists but not executable")
                print(f"     Run: chmod +x {script}")
                all_ok = False
        else:
            print(f"  ❌ {script:30s} - NOT FOUND")
            all_ok = False
    
    return all_ok

def check_directories():
    """Verify required directories exist"""
    print("\n📁 Checking directories...")
    
    dirs = ["data", "logs", "src"]
    
    all_ok = True
    for dir_name in dirs:
        path = Path(dir_name)
        if path.is_dir():
            print(f"  ✅ {dir_name}/")
        else:
            print(f"  ❌ {dir_name}/ - NOT FOUND")
            all_ok = False
    
    return all_ok

def check_disk_space():
    """Verify adequate disk space"""
    print("\n💿 Checking disk space...")
    
    try:
        result = subprocess.run(
            ["df", "-h", "."],
            capture_output=True,
            text=True
        )
        
        lines = result.stdout.strip().split('\n')
        if len(lines) >= 2:
            parts = lines[1].split()
            available = parts[3]
            print(f"  Available: {available}")
            
            # Parse and warn if < 10GB
            if 'G' in available:
                gb = float(available.replace('G', ''))
                if gb < 10:
                    print(f"  ⚠️  Low disk space! Recommend 10GB+ free")
                    return False
        
        return True
    except:
        print("  ⚠️  Could not check disk space")
        return True

def check_memory():
    """Verify system has adequate memory"""
    print("\n🧠 Checking memory...")
    
    try:
        import psutil
        mem = psutil.virtual_memory()
        total_gb = mem.total / (1024**3)
        available_gb = mem.available / (1024**3)
        
        print(f"  Total: {total_gb:.1f}GB")
        print(f"  Available: {available_gb:.1f}GB")
        
        if total_gb < 15:
            print(f"  ⚠️  Recommended: 16GB+ for best performance")
        
        if available_gb < 4:
            print(f"  ⚠️  Low available memory. Close some apps.")
            return False
        
        return True
    except ImportError:
        print("  ⚠️  psutil not installed, cannot check memory")
        return True

def main():
    print("=" * 80)
    print("  HEALTH CHECK - Sovereign AI Orchestrator")
    print("=" * 80)
    
    checks = [
        ("Python Version", check_python_version),
        ("Dependencies", check_dependencies),
        ("Databases", check_databases),
        ("Scripts", check_scripts),
        ("Directories", check_directories),
        ("Disk Space", check_disk_space),
        ("Memory", check_memory),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n❌ {name} check failed with error: {e}")
            results.append((name, False))
    
    # Summary
    print("\n" + "=" * 80)
    print("  SUMMARY")
    print("=" * 80)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status:10s} {name}")
    
    print()
    print(f"  Score: {passed}/{total} checks passed")
    
    if passed == total:
        print("\n  ✅ System is HEALTHY and ready for operation!")
        sys.exit(0)
    elif passed >= total * 0.7:
        print("\n  ⚠️  System is mostly healthy but has some issues.")
        print("     Review failures above and fix before production use.")
        sys.exit(1)
    else:
        print("\n  ❌ System has CRITICAL issues!")
        print("     Fix all failures before using.")
        sys.exit(2)

if __name__ == "__main__":
    main()
