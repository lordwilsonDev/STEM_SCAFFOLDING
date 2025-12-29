#!/usr/bin/env python3
"""
Real-Time Sovereignty Dashboard
Displays live system metrics and sovereignty score in the terminal
"""

import curses
import time
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, "src")

from lssi_metrics_collector import LSSIMetricsCollector
from telemetry_sovereignty_v2 import TelemetrySovereignty, ProofStatus


def draw_dashboard(stdscr, collector, engine):
    """Draw the dashboard UI"""
    curses.curs_set(0)  # Hide cursor
    stdscr.nodelay(1)  # Non-blocking input
    
    # Colors
    curses.init_pair(1, curses.COLOR_GREEN, curses.COLOR_BLACK)
    curses.init_pair(2, curses.COLOR_YELLOW, curses.COLOR_BLACK)
    curses.init_pair(3, curses.COLOR_RED, curses.COLOR_BLACK)
    curses.init_pair(4, curses.COLOR_CYAN, curses.COLOR_BLACK)
    curses.init_pair(5, curses.COLOR_MAGENTA, curses.COLOR_BLACK)
    
    while True:
        stdscr.clear()
        height, width = stdscr.getmaxyx()
        
        # Header
        title = "🏔️  SOVEREIGN AI ORCHESTRATOR - LIVE DASHBOARD"
        stdscr.addstr(0, (width - len(title)) // 2, title, curses.A_BOLD | curses.color_pair(4))
        stdscr.addstr(1, 0, "=" * width)
        
        # Collect metrics
        try:
            metrics = collector.collect_sovereignty()
            report = engine.evaluate_all(metrics)
            score = engine.total_score
        except Exception as e:
            stdscr.addstr(3, 2, f"Error collecting metrics: {e}", curses.color_pair(3))
            stdscr.refresh()
            time.sleep(5)
            continue
        
        row = 3
        
        # Sovereignty Score (BIG)
        score_color = curses.color_pair(1) if score >= 9.0 else curses.color_pair(2) if score >= 8.0 else curses.color_pair(3)
        score_text = f"SOVEREIGNTY SCORE: {score:.1f}/10.0"
        stdscr.addstr(row, (width - len(score_text)) // 2, score_text, curses.A_BOLD | score_color)
        row += 2
        
        # Layer 4: Thermal
        thermal = metrics['layer4_thermal']
        stdscr.addstr(row, 2, "Layer 4: Thermal (M4 Silicon)", curses.A_BOLD | curses.color_pair(4))
        row += 1
        
        temp_color = curses.color_pair(1) if thermal['cpu_temp'] < 80 else curses.color_pair(2) if thermal['cpu_temp'] < 90 else curses.color_pair(3)
        stdscr.addstr(row, 4, f"CPU Temperature: {thermal['cpu_temp']:.1f}°C", temp_color)
        row += 1
        
        pcore_color = curses.color_pair(1) if thermal['p_core_residency'] > 85 else curses.color_pair(2)
        stdscr.addstr(row, 4, f"P-Core Residency: {thermal['p_core_residency']:.1f}%", pcore_color)
        stdscr.addstr(row, 30, f"E-Core: {thermal['e_core_residency']:.1f}%")
        row += 1
        
        stdscr.addstr(row, 4, f"Thermal Level: {thermal['thermal_level']}", curses.color_pair(2) if thermal['thermal_level'] > 5 else 0)
        stdscr.addstr(row, 30, f"ANE Power: {thermal['ane_power']:.2f}W")
        row += 1
        
        source_color = curses.color_pair(1) if thermal['source'] == 'asitop' else curses.color_pair(2)
        stdscr.addstr(row, 4, f"Source: {thermal['source']}", source_color)
        row += 2
        
        # Layer 8: Worker Pool
        workers = metrics['layer8_workers']
        stdscr.addstr(row, 2, "Layer 8: Worker Pool", curses.A_BOLD | curses.color_pair(4))
        row += 1
        
        worker_color = curses.color_pair(1) if workers['active_workers'] > 0 else curses.color_pair(2)
        stdscr.addstr(row, 4, f"Active Workers: {workers['active_workers']}", worker_color)
        row += 1
        
        if workers['active_workers'] > 0:
            stdscr.addstr(row, 4, f"Total Memory: {workers['total_memory_mb']:.1f} MB")
            stdscr.addstr(row, 35, f"Avg/Worker: {workers['avg_memory_per_worker_mb']:.1f} MB")
        else:
            stdscr.addstr(row, 4, "No active workers (idle)", curses.color_pair(2))
        row += 2
        
        # Layer 11: Task State
        tasks = metrics['layer11_tasks']
        stdscr.addstr(row, 2, "Layer 11: Task State", curses.A_BOLD | curses.color_pair(4))
        row += 1
        
        stdscr.addstr(row, 4, f"Tasks (last hour): {tasks['tasks_last_hour']}")
        row += 1
        
        tps_color = curses.color_pair(1) if tasks['estimated_tps'] > 0.5 else curses.color_pair(2)
        stdscr.addstr(row, 4, f"Estimated TPS: {tasks['estimated_tps']:.2f}", tps_color)
        row += 2
        
        # Proof Obligations Summary
        stdscr.addstr(row, 2, "Proof Obligations (10 Total)", curses.A_BOLD | curses.color_pair(4))
        row += 1
        
        passing = sum(1 for r in engine.results.values() if r.status == ProofStatus.PASS)
        warnings = sum(1 for r in engine.results.values() if r.status == ProofStatus.WARN)
        failing = sum(1 for r in engine.results.values() if r.status == ProofStatus.FAIL)
        
        stdscr.addstr(row, 4, f"✅ Passing: {passing}", curses.color_pair(1))
        stdscr.addstr(row, 25, f"⚠️  Warnings: {warnings}", curses.color_pair(2))
        stdscr.addstr(row, 50, f"❌ Failing: {failing}", curses.color_pair(3))
        row += 2
        
        # Show failing/warning POs
        if failing > 0 or warnings > 0:
            stdscr.addstr(row, 2, "Issues:", curses.A_BOLD)
            row += 1
            
            for po_id, result in engine.results.items():
                if result.status in [ProofStatus.FAIL, ProofStatus.WARN]:
                    color = curses.color_pair(3) if result.status == ProofStatus.FAIL else curses.color_pair(2)
                    icon = "❌" if result.status == ProofStatus.FAIL else "⚠️ "
                    text = f"{icon} {po_id}: {result.obligation.name} = {result.value:.2f}{result.unit}"
                    if row < height - 3:
                        stdscr.addstr(row, 4, text[:width-6], color)
                        row += 1
        
        # Footer
        row = height - 2
        stdscr.addstr(row, 0, "─" * width)
        footer = f"Press 'q' to quit | Refresh: 5s | {time.strftime('%Y-%m-%d %H:%M:%S')}"
        stdscr.addstr(row + 1, 2, footer)
        
        stdscr.refresh()
        
        # Check for quit
        key = stdscr.getch()
        if key == ord('q') or key == ord('Q'):
            break
        
        # Wait 5 seconds
        time.sleep(5)


def main_dashboard():
    """Main entry point"""
    collector = LSSIMetricsCollector("data/lssi_metrics.db")
    engine = TelemetrySovereignty()
    
    try:
        curses.wrapper(draw_dashboard, collector, engine)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    print("Starting Sovereignty Dashboard...")
    print("Press 'q' to quit")
    time.sleep(1)
    main_dashboard()
