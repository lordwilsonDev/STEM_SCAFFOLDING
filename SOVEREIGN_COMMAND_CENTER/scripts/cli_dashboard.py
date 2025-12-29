#!/usr/bin/env python3
"""
CLI DASHBOARD - Lord Protocol v2.0
Beautiful terminal-based dashboard
"""
import asyncio, subprocess, time, os
from datetime import datetime
from pathlib import Path

# ANSI Colors
class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    DIM = '\033[2m'
    
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    PURPLE = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'
    
    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_BLUE = '\033[44m'

def clear():
    os.system('clear')

def get_memory():
    try:
        r = subprocess.run(['vm_stat'], capture_output=True, text=True, timeout=5)
        stats = {}
        for line in r.stdout.split('\n')[1:]:
            if ':' in line:
                k, v = line.split(':')
                try: stats[k.strip()] = int(v.strip().rstrip('.'))
                except: pass
        active = stats.get('Pages active', 0) * 16384
        wired = stats.get('Pages wired down', 0) * 16384
        compressed = stats.get('Pages occupied by compressor', 0) * 16384
        used_gb = (active + wired + compressed) / (1024**3)
        return round(used_gb, 1), round(used_gb / 16 * 100, 1)
    except:
        return 0, 0

def get_thermal():
    try:
        f = Path("/tmp/energy_breaker_thermal_signal")
        if f.exists(): return f.read_text().strip()
    except: pass
    return "Nominal"

def get_breaker_state():
    try:
        f = Path.home() / "STEM_SCAFFOLDING" / "logs" / "circuit_breaker.log"
        if f.exists():
            for line in reversed(f.read_text().split('\n')[-20:]):
                if "STATE TRANSITION" in line:
                    return line.split("→")[-1].strip()
    except: pass
    return "unknown"

def check_port(port):
    try:
        r = subprocess.run(['lsof', '-i', f':{port}', '-t'], capture_output=True, text=True, timeout=2)
        return bool(r.stdout.strip())
    except:
        return False

def bar(value, max_val, width=30, fill_char='█', empty_char='░'):
    filled = int(value / max_val * width)
    return fill_char * filled + empty_char * (width - filled)

def color_value(value, warn, crit):
    if value >= crit: return f"{Colors.RED}{value}{Colors.RESET}"
    if value >= warn: return f"{Colors.YELLOW}{value}{Colors.RESET}"
    return f"{Colors.GREEN}{value}{Colors.RESET}"

async def render():
    while True:
        clear()
        mem_gb, mem_pct = get_memory()
        thermal = get_thermal()
        breaker = get_breaker_state()
        
        # Header
        print(f"{Colors.CYAN}{Colors.BOLD}")
        print("╔══════════════════════════════════════════════════════════════════╗")
        print("║           🏰 SOVEREIGN COMMAND CENTER - CLI DASHBOARD            ║")
        print("║                        Lord Protocol v2.0                        ║")
        print("╚══════════════════════════════════════════════════════════════════╝")
        print(f"{Colors.RESET}")
        
        # Status Bar
        now = datetime.now().strftime("%H:%M:%S")
        breaker_color = Colors.GREEN if breaker == "nominal" else Colors.YELLOW if breaker == "warning" else Colors.RED
        print(f"  ⏱️  {now}  │  🔋 Breaker: {breaker_color}{breaker.upper()}{Colors.RESET}")
        print()
        
        # System Metrics
        print(f"{Colors.BOLD}  📊 SYSTEM METRICS{Colors.RESET}")
        print(f"  {'─' * 62}")
        
        mem_color = Colors.GREEN if mem_pct < 70 else Colors.YELLOW if mem_pct < 85 else Colors.RED
        print(f"  💾 Memory:  {mem_color}{bar(mem_pct, 100)}{Colors.RESET} {mem_gb}GB ({mem_pct}%)")
        
        thermal_color = Colors.GREEN if thermal == "Nominal" else Colors.YELLOW if thermal == "Moderate" else Colors.RED
        print(f"  🌡️  Thermal: {thermal_color}{thermal}{Colors.RESET}")
        print()
        
        # Services
        print(f"{Colors.BOLD}  🔌 SERVICES{Colors.RESET}")
        print(f"  {'─' * 62}")
        
        services = [
            ("Guardian", 8080), ("Ollama", 11434), ("Redis", 6379),
            ("Axiom Bridge", 8005), ("Postgres", 5432), ("Homarr", 7575),
            ("Telemetry", 8888)
        ]
        
        row = "  "
        for i, (name, port) in enumerate(services):
            status = "●" if check_port(port) else "○"
            color = Colors.GREEN if check_port(port) else Colors.RED
            row += f"{color}{status}{Colors.RESET} {name:<12}"
            if (i + 1) % 4 == 0:
                print(row)
                row = "  "
        if row.strip():
            print(row)
        print()
        
        # Recent Logs
        print(f"{Colors.BOLD}  📜 RECENT ACTIVITY{Colors.RESET}")
        print(f"  {'─' * 62}")
        
        try:
            log_file = Path.home() / "STEM_SCAFFOLDING" / "logs" / "circuit_breaker.log"
            if log_file.exists():
                lines = log_file.read_text().strip().split('\n')[-5:]
                for line in lines:
                    if len(line) > 70:
                        line = line[:70] + "..."
                    color = Colors.YELLOW if "WARNING" in line else Colors.RED if "ERROR" in line else Colors.DIM
                    print(f"  {color}{line}{Colors.RESET}")
        except:
            print(f"  {Colors.DIM}No logs available{Colors.RESET}")
        
        print()
        print(f"  {Colors.DIM}Press Ctrl+C to exit • Refreshing every 2s{Colors.RESET}")
        
        await asyncio.sleep(2)

if __name__ == "__main__":
    try:
        asyncio.run(render())
    except KeyboardInterrupt:
        print(f"\n{Colors.CYAN}👋 Goodbye!{Colors.RESET}")
