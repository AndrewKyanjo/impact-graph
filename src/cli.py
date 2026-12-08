import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from src.queries import export_viz_html, get_blast_radius, get_stats, get_upstream
from src.scanner import build_lineage_graph

app = typer.Typer(
    name="ml-lineage-relate",
    help="Embedded ML & Data Pipeline Blast-Radius Engine powered by Relate by Neo4j.",
)
console = Console()

TYPE_COLORS = {
    "SourceTable": "cyan",
    "Column": "yellow",
    "Transform": "magenta",
    "Model": "green",
    "Endpoint": "bold red",
}
