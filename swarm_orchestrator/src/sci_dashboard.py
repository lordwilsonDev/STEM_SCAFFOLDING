#!/usr/bin/env python3
"""
SCI - Swarm Command Interface
Real-time terminal dashboard for monitoring the swarm

Provides complete visibility into:
- Active worker instances
- System health (CPU, RAM usage)
- Convergence progress
- Tier utilization
"""

import asyncio
import psutil
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.progress import Progress, BarColumn, TextColumn
from datetime import datetime
import sys

# Import coordinator components
sys.path.append('.')
from coordinator import Coordinator

console = Console()


class SwarmCommandInterface:
    """
    The operational cockpit for the swarm.
    
    Real-time monitoring dashboard that runs in the terminal.
    """
    
    def __init__(self, coordinator: Coordinator):
        self.coordinator = coordinator
        self.start_time = datetime.now()
        
    def generate_layout(self) -> Layout:
        """Generate the dashboard layout"""
        layout = Layout()
        
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )
        
        layout["main"].split_row(
            Layout(name="workers", ratio=2),
            Layout(name="stats", ratio=1)
        )
        
        return layout
        
    async def generate_header(self) -> Panel:
        """Generate header with title and uptime"""
        uptime = datetime.now() - self.start_time
        uptime_str = str(uptime).split('.')[0]  # Remove microseconds
        
        header_text = f"[bold cyan]🌊 MCP SWARM COMMAND INTERFACE (SCI)[/bold cyan]\n"
        header_text += f"Uptime: {uptime_str} | Status: [green]OPERATIONAL[/green]"
        
        return Panel(header_text, style="bold white on blue")
        
    async def generate_worker_table(self) -> Table:
        """Generate table of active workers"""
        table = Table(title="[bold]Active Swarm Instances[/bold]", show_header=True)
        
        table.add_column("Worker ID", style="cyan")
        table.add_column("Tier", style="magenta")
        table.add_column("PID", style="yellow")
        table.add_column("Task ID", style="green")
        table.add_column("RAM (MB)", style="blue", justify="right")
        table.add_column("Status", style="white")
        
        # Get active workers
        for worker in self.coordinator.worker_manager.active_workers.values():
            # Color code by tier
            tier_color = {
                'worker': 'green',
                'reasoner': 'yellow',
                'strategist': 'red'
            }.get(worker.tier.value, 'white')
            
            table.add_row(
                worker.id,
                f"[{tier_color}]{worker.tier.value.upper()}[/{tier_color}]",
                str(worker.pid),
                worker.task_id[:8] if worker.task_id else "-",
                f"{worker.memory_mb:.0f}",
                "🟢 RUNNING" if worker.status == "running" else "🔴 ZOMBIE"
            )
            
        if len(self.coordinator.worker_manager.active_workers) == 0:
            table.add_row("-", "-", "-", "-", "-", "[dim]No active workers (Zero Waste Mode)[/dim]")
            
        return table
        
    async def generate_stats_panel(self) -> Panel:
        """Generate system stats panel"""
        status = await self.coordinator.get_status()
        
        # System resources
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        memory_gb = memory.used / (1024**3)
        memory_total_gb = memory.total / (1024**3)
        memory_percent = memory.percent
        
        # Worker stats
        worker_stats = status['workers']
        total_workers = worker_stats['total_workers']
        total_memory_mb = worker_stats['total_memory_mb']
        
        # Queue stats
        queue_stats = status['queue']
        
        # Health stats
        health = status['health']
        
        stats_text = f"""[bold]📊 SYSTEM HEALTH[/bold]

[yellow]CPU Usage:[/yellow] {cpu_percent:.1f}%
[yellow]System RAM:[/yellow] {memory_gb:.1f}GB / {memory_total_gb:.1f}GB ({memory_percent:.1f}%)
[yellow]Swarm RAM:[/yellow] {total_memory_mb:.0f}MB

[bold]👥 WORKER SWARM[/bold]

[green]Active Workers:[/green] {total_workers}
[cyan]├─ Workers:[/cyan] {worker_stats['by_tier'].get('worker', {}).get('count', 0)}/100
[yellow]├─ Reasoners:[/yellow] {worker_stats['by_tier'].get('reasoner', {}).get('count', 0)}/10
[red]└─ Strategists:[/red] {worker_stats['by_tier'].get('strategist', {}).get('count', 0)}/1

[bold]📋 TASK QUEUE[/bold]

[blue]Pending:[/blue] {queue_stats['pending']}
[green]Running:[/green] {queue_stats['running']}
[cyan]Completed:[/cyan] {queue_stats['completed']}
[red]Failed:[/red] {queue_stats['failed']}

[bold]🛡️ HEALTH[/bold]

[green]Healthy:[/green] {health.get('health_percentage', 100):.0f}%
[yellow]Healing Events:[/yellow] {health.get('healing_events_total', 0)}
"""
        
        return Panel(stats_text, title="[bold]Stats & Health[/bold]", border_style="green")
        
    async def generate_footer(self) -> Panel:
        """Generate footer with convergence progress"""
        status = await self.coordinator.get_status()
        queue_stats = status['queue']
        
        total_tasks = queue_stats['pending'] + queue_stats['running'] + queue_stats['completed']
        if total_tasks > 0:
            completion = (queue_stats['completed'] / total_tasks) * 100
            footer_text = f"[bold]Convergence Progress:[/bold] {completion:.1f}% ({queue_stats['completed']}/{total_tasks} tasks)"
        else:
            footer_text = "[bold]Convergence Progress:[/bold] Ready for tasks"
            
        return Panel(footer_text, style="bold white on green")
        
    async def run(self):
        """Run the dashboard"""
        layout = self.generate_layout()
        
        with Live(layout, refresh_per_second=2, screen=True) as live:
            while True:
                try:
                    # Update all panels
                    layout["header"].update(await self.generate_header())
                    layout["workers"].update(await self.generate_worker_table())
                    layout["stats"].update(await self.generate_stats_panel())
                    layout["footer"].update(await self.generate_footer())
                    
                    await asyncio.sleep(0.5)
                    
                except KeyboardInterrupt:
                    console.print("\n[yellow]Dashboard stopped[/yellow]")
                    break
                except Exception as e:
                    console.print(f"\n[red]Error: {e}[/red]")
                    await asyncio.sleep(1)


async def main():
    """Launch the SCI dashboard"""
    console.print("[bold cyan]🚀 Launching SCI (Swarm Command Interface)...[/bold cyan]")
    
    # Create and start coordinator
    coordinator = Coordinator()
    await coordinator.start()
    
    # Wait a moment for coordinator to initialize
    await asyncio.sleep(1)
    
    # Submit example tasks
    console.print("[yellow]📥 Submitting example tasks for demonstration...[/yellow]")
    
    for i in range(5):
        await coordinator.submit_task({
            'type': 'code_scan',
            'params': {'file_count': 100},
            'priority': 5
        })
        
    await coordinator.submit_task({
        'type': 'code_analysis',
        'params': {'requires_context': True},
        'priority': 7
    })
    
    # Launch dashboard
    sci = SwarmCommandInterface(coordinator)
    await sci.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[bold red]Shutting down...[/bold red]")
