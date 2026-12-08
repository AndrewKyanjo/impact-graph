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


@app.command("blast-radius")
def blast_radius(
    column: str = typer.Argument(
        ..., help="Column name to analyze (e.g., credit_score or usd_rate)."
    ),
    db: str = typer.Option(
        "data/lineage.rl", help="Path to the Relate .rl database file."
    ),
):
    """Show every downstream transform, feature, ML model, and API endpoint impacted by a column."""
    results = get_blast_radius(db, column)
    if not results:
        console.print(
            f"[yellow]No downstream impact found for column '{column}'.[/yellow]"
        )
        raise typer.Exit()

    table = Table(title=f"Blast Radius for Column: {column}", show_lines=True)
    table.add_column("Hops", justify="center", style="bold")
    table.add_column("Type")
    table.add_column("Impacted Asset", style="bold white")
    table.add_column("Source File / Table", style="dim")

    for item in results:
        color = TYPE_COLORS.get(item["type"], "white")
        table.add_row(
            str(item["hops"]),
            f"[{color}]{item['type']}[/{color}]",
            item["name"],
            item["location"],
        )

    console.print(table)

    models = [r["name"] for r in results if r["type"] == "Model"]
    endpoints = [r["name"] for r in results if r["type"] == "Endpoint"]
    risk = "HIGH" if endpoints else ("MEDIUM" if models else "LOW")
    risk_color = (
        "red" if risk == "HIGH" else ("yellow" if risk == "MEDIUM" else "green")
    )

    console.print(
        Panel(
            f"[bold {risk_color}]Risk Level: {risk}[/bold {risk_color}]\n"
            f"Impacted Models ({len(models)}): {', '.join(models) or 'None'}\n"
            f"Impacted Live Endpoints ({len(endpoints)}): {', '.join(endpoints) or 'None'}",
            title="Impact Summary",
        )
    )


@app.command()
def upstream(
    endpoint: str = typer.Argument(
        ..., help="Endpoint route to trace backwards (e.g., /v1/predict/fraud)."
    ),
    db: str = typer.Option(
        "data/lineage.rl", help="Path to the Relate .rl database file."
    ),
):
    """Trace an API endpoint backwards to every model, transform, column, and raw table it relies on."""
    results = get_upstream(db, endpoint)
    if not results:
        console.print(
            f"[yellow]No upstream dependencies found for endpoint '{endpoint}'.[/yellow]"
        )
        raise typer.Exit()

    table = Table(title=f"Upstream Dependencies for: {endpoint}", show_lines=True)
    table.add_column("Hops Back", justify="center", style="bold")
    table.add_column("Type")
    table.add_column("Dependency", style="bold white")
    table.add_column("Source File / Table", style="dim")

    for item in results:
        color = TYPE_COLORS.get(item["type"], "white")
        table.add_row(
            str(item["hops"]),
            f"[{color}]{item['type']}[/{color}]",
            item["name"],
            item["location"],
        )

    console.print(table)


@app.command()
def stats(
    db: str = typer.Option(
        "data/lineage.rl", help="Path to the Relate .rl database file."
    ),
):
    """Display node and relationship counts stored in the Relate graph."""
    data = get_stats(db)

    node_table = Table(title="Nodes in Relate Graph")
    node_table.add_column("Label", style="bold cyan")
    node_table.add_column("Count", justify="right")
    for n in data["nodes"]:
        node_table.add_row(n["label"], str(n["count"]))

    edge_table = Table(title="Relationships in Relate Graph")
    edge_table.add_column("Type", style="bold magenta")
    edge_table.add_column("Count", justify="right")
    for e in data["relationships"]:
        edge_table.add_row(e["type"], str(e["count"]))

    console.print(node_table)
    console.print(edge_table)


@app.command()
def viz(
    output: str = typer.Option("lineage_graph.html", help="Output HTML file path."),
    column: str = typer.Option(
        None, help="Optional column name to visualize only its blast radius."
    ),
    db: str = typer.Option(
        "data/lineage.rl", help="Path to the Relate .rl database file."
    ),
):
    """Export an interactive HTML graph powered by neo4j-viz."""
    out_path = export_viz_html(db_path=db, output_path=output, column_name=column)
    console.print(f"[green]Interactive graph saved to:[/green] {out_path}")
    console.print("Open it in your browser to explore the lineage graph!")


if __name__ == "__main__":
    app()
