"""Real-time monitoring dashboard using Rich."""

import threading
import time
from datetime import datetime, timezone

from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text

from .stats import StatsCollector


class MonitoringDashboard:
    """Real-time terminal dashboard for monitoring log injection."""

    def __init__(
        self,
        stats_collector: StatsCollector,
        refresh_interval: float = 1.0,
    ):
        """
        Initialize the dashboard.

        Args:
            stats_collector: Statistics collector instance.
            refresh_interval: Dashboard refresh interval in seconds.
        """
        self.stats = stats_collector
        self.refresh_interval = refresh_interval
        self.console = Console()
        self._running = False
        self._live: Live | None = None
        self._thread: threading.Thread | None = None

    def _create_header(self) -> Panel:
        """Create the header panel."""
        header_text = Text()
        header_text.append("ELASTICSEARCH LOG INJECTOR", style="bold cyan")
        header_text.append(" | ", style="dim")
        header_text.append("Real-Time Monitor", style="green")
        return Panel(header_text, style="bold white")

    def _create_cluster_panel(self) -> Panel:
        """Create the Elasticsearch cluster status panel."""
        es_stats = self.stats.get_elasticsearch_stats()

        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_column("Key", style="dim")
        table.add_column("Value")

        # Connection status
        if es_stats.connected:
            status = Text("CONNECTED", style="bold green")
        else:
            status = Text("DISCONNECTED", style="bold red")

        table.add_row("Status:", status)
        table.add_row("Cluster:", Text(es_stats.cluster_name or "N/A", style="cyan"))

        # Health status with color
        health_style = {
            "green": "bold green",
            "yellow": "bold yellow",
            "red": "bold red",
        }.get(es_stats.cluster_status, "dim")
        table.add_row(
            "Health:",
            Text(es_stats.cluster_status.upper(), style=health_style),
        )

        table.add_row("Nodes:", str(es_stats.number_of_nodes))
        table.add_row("Shards:", str(es_stats.active_shards))

        return Panel(table, title="Elasticsearch Cluster", border_style="blue")

    def _create_stats_panel(self) -> Panel:
        """Create the overall statistics panel."""
        overall = self.stats.get_overall_stats()

        table = Table(show_header=False, box=None, padding=(0, 1))
        table.add_column("Metric", style="dim")
        table.add_column("Value", justify="right")

        # Runtime
        if overall.start_time:
            runtime = datetime.now(timezone.utc) - overall.start_time
            hours, remainder = divmod(int(runtime.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            runtime_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            runtime_str = "00:00:00"

        table.add_row("Runtime:", Text(runtime_str, style="cyan"))
        table.add_row("", "")

        # Events
        table.add_row(
            "Generated:",
            Text(f"{overall.total_events_generated:,}", style="white"),
        )
        table.add_row(
            "Indexed:",
            Text(f"{overall.total_events_indexed:,}", style="green"),
        )
        if overall.total_events_failed > 0:
            table.add_row(
                "Failed:",
                Text(f"{overall.total_events_failed:,}", style="red"),
            )
        else:
            table.add_row("Failed:", Text("0", style="dim"))

        table.add_row("", "")

        # Rates
        table.add_row(
            "Current Rate:",
            Text(f"{overall.current_rate:.1f} evt/s", style="yellow"),
        )
        table.add_row(
            "Average Rate:",
            Text(f"{overall.average_rate:.1f} evt/s", style="cyan"),
        )
        table.add_row(
            "Peak Rate:",
            Text(f"{overall.peak_rate:.1f} evt/s", style="magenta"),
        )

        table.add_row("", "")
        table.add_row("Batches:", f"{overall.total_batches:,}")

        if overall.last_batch_duration_ms > 0:
            table.add_row(
                "Last Batch:",
                f"{overall.last_batch_size} in {overall.last_batch_duration_ms:.0f}ms",
            )

        return Panel(table, title="Injection Statistics", border_style="green")

    def _create_generators_panel(self) -> Panel:
        """Create the per-generator statistics panel."""
        gen_stats = self.stats.get_generator_stats()

        table = Table(box=None, padding=(0, 1))
        table.add_column("Generator", style="cyan")
        table.add_column("Generated", justify="right")
        table.add_column("Indexed", justify="right", style="green")
        table.add_column("Failed", justify="right")
        table.add_column("Rate", justify="right", style="yellow")

        for name, stats in sorted(gen_stats.items()):
            failed_style = "red" if stats.events_failed > 0 else "dim"
            table.add_row(
                name,
                f"{stats.events_generated:,}",
                f"{stats.events_indexed:,}",
                Text(f"{stats.events_failed:,}", style=failed_style),
                f"{stats.events_per_second:.1f}/s",
            )

        if not gen_stats:
            table.add_row("No generators active", "", "", "", "")

        return Panel(table, title="Generator Statistics", border_style="yellow")

    def _create_indices_panel(self) -> Panel:
        """Create the index statistics panel."""
        es_stats = self.stats.get_elasticsearch_stats()

        table = Table(box=None, padding=(0, 1))
        table.add_column("Index", style="cyan")
        table.add_column("Documents", justify="right", style="green")
        table.add_column("Size", justify="right")

        for index_name, index_stats in sorted(es_stats.indices.items()):
            doc_count = index_stats.get("doc_count", 0)
            size_bytes = index_stats.get("size_bytes", 0)

            # Format size
            if size_bytes >= 1024 * 1024 * 1024:
                size_str = f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
            elif size_bytes >= 1024 * 1024:
                size_str = f"{size_bytes / (1024 * 1024):.1f} MB"
            elif size_bytes >= 1024:
                size_str = f"{size_bytes / 1024:.1f} KB"
            else:
                size_str = f"{size_bytes} B"

            table.add_row(index_name, f"{doc_count:,}", size_str)

        if not es_stats.indices:
            table.add_row("No indices yet", "", "")

        return Panel(table, title="Index Statistics", border_style="magenta")

    def _create_rate_chart(self) -> Panel:
        """Create a simple ASCII rate chart."""
        history = self.stats.get_rate_history()

        if not history:
            return Panel(
                Text("Waiting for data...", style="dim"),
                title="Rate History (events/sec)",
                border_style="cyan",
            )

        # Get last 50 data points for display
        display_history = history[-50:]
        rates = [r for _, r in display_history]

        if not rates:
            return Panel(
                Text("Waiting for data...", style="dim"),
                title="Rate History (events/sec)",
                border_style="cyan",
            )

        max_rate = max(rates) if rates else 1
        min_rate = min(rates) if rates else 0

        # Create simple sparkline
        chart_height = 6
        chart_width = min(len(rates), 50)

        lines = []
        for row in range(chart_height, 0, -1):
            threshold = min_rate + (max_rate - min_rate) * (row / chart_height)
            line = ""
            for rate in rates[-chart_width:]:
                if rate >= threshold:
                    line += "█"
                elif rate >= threshold - (max_rate - min_rate) / (chart_height * 2):
                    line += "▄"
                else:
                    line += " "
            lines.append(line)

        chart_text = "\n".join(lines)
        chart_text += f"\n{'─' * chart_width}"
        chart_text += f"\nMax: {max_rate:.1f}/s  Current: {rates[-1]:.1f}/s  Min: {min_rate:.1f}/s"

        return Panel(
            Text(chart_text, style="green"),
            title="Rate History (events/sec)",
            border_style="cyan",
        )

    def _create_layout(self) -> Layout:
        """Create the dashboard layout."""
        layout = Layout()

        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body"),
            Layout(name="footer", size=10),
        )

        layout["body"].split_row(
            Layout(name="left"),
            Layout(name="right"),
        )

        layout["left"].split_column(
            Layout(name="cluster"),
            Layout(name="stats"),
        )

        layout["right"].split_column(
            Layout(name="generators"),
            Layout(name="indices"),
        )

        return layout

    def _render(self) -> Layout:
        """Render the complete dashboard."""
        layout = self._create_layout()

        layout["header"].update(self._create_header())
        layout["cluster"].update(self._create_cluster_panel())
        layout["stats"].update(self._create_stats_panel())
        layout["generators"].update(self._create_generators_panel())
        layout["indices"].update(self._create_indices_panel())
        layout["footer"].update(self._create_rate_chart())

        return layout

    def start(self):
        """Start the dashboard in a separate thread."""
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        """Run the dashboard loop."""
        with Live(
            self._render(),
            console=self.console,
            refresh_per_second=1 / self.refresh_interval,
            screen=True,
        ) as live:
            self._live = live
            while self._running:
                self.stats.update_rates()
                live.update(self._render())
                time.sleep(self.refresh_interval)

    def stop(self):
        """Stop the dashboard."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=2)

    def print_final_stats(self):
        """Print final statistics after injection completes."""
        self.console.print("\n")
        self.console.print(Panel.fit(
            "[bold green]Injection Complete[/bold green]",
            border_style="green",
        ))

        overall = self.stats.get_overall_stats()
        gen_stats = self.stats.get_generator_stats()

        # Summary table
        table = Table(title="Final Summary", show_header=True)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", justify="right")

        if overall.start_time:
            runtime = datetime.now(timezone.utc) - overall.start_time
            hours, remainder = divmod(int(runtime.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            runtime_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            runtime_str = "00:00:00"

        table.add_row("Total Runtime", runtime_str)
        table.add_row("Events Generated", f"{overall.total_events_generated:,}")
        table.add_row("Events Indexed", f"{overall.total_events_indexed:,}")
        table.add_row("Events Failed", f"{overall.total_events_failed:,}")
        table.add_row("Total Batches", f"{overall.total_batches:,}")
        table.add_row("Average Rate", f"{overall.average_rate:.1f} events/sec")
        table.add_row("Peak Rate", f"{overall.peak_rate:.1f} events/sec")

        self.console.print(table)

        # Per-generator breakdown
        if gen_stats:
            gen_table = Table(title="Per-Generator Breakdown", show_header=True)
            gen_table.add_column("Generator", style="cyan")
            gen_table.add_column("Indexed", justify="right", style="green")
            gen_table.add_column("Failed", justify="right", style="red")

            for name, stats in sorted(gen_stats.items()):
                gen_table.add_row(
                    name,
                    f"{stats.events_indexed:,}",
                    f"{stats.events_failed:,}",
                )

            self.console.print(gen_table)
