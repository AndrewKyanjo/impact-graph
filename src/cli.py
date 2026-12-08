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


@app.command()
def scan(
    pipeline_dir: str = typer.Option(
        "sample_pipeline", help="Path to the pipeline folder to scan."
    ),
    db: str = typer.Option(
        "data/lineage.rl", help="Path to the Relate .rl database file."
    ),
):
    """Scan SQL and Python files and build the persistent Relate lineage graph."""
    build_lineage_graph(pipeline_dir=pipeline_dir, db_path=db)
