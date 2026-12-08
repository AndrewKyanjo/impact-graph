from pathlib import Path
import relate
from relate.viz import to_visualization_graph


def _connect(db_path: str):
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"Database '{db_path}' not found. Run 'python -m src.cli scan' first."
        )
    return relate.connect(db_path)


def get_blast_radius(db_path: str, column_name: str) -> list[dict]:
    """Return every downstream transform, column, model, and endpoint impacted by a column."""
    db = _connect(db_path)
    try:
        rows = db.execute(
            """
            MATCH path = (c:Column {name: $col_name})
                -[:FEEDS_INTO|PRODUCES|USED_BY_MODEL|SERVED_BY*1..6]->(downstream)
            WITH downstream, min(length(path)) AS hops
            RETURN
                labels(downstream) AS labels,
                coalesce(downstream.name, downstream.route) AS name,
                coalesce(downstream.file, downstream.table, '') AS location,
                hops
            ORDER BY hops ASC, name ASC
            """,
            {"col_name": column_name},
        )
        return [
            {
                "type": row["labels"][0] if row["labels"] else "Unknown",
                "name": row["name"],
                "location": row["location"],
                "hops": row["hops"],
            }
            for row in rows
        ]
    finally:
        if hasattr(db, "close"):
            db.close()


def get_upstream(db_path: str, route: str) -> list[dict]:
    """Walk backwards from an API endpoint to find every model, feature, transform, and raw table it depends on."""
    db = _connect(db_path)
    try:
        rows = db.execute(
            """
            MATCH path = (upstream)
                -[:HAS_COLUMN|FEEDS_INTO|PRODUCES|USED_BY_MODEL|SERVED_BY*1..6]->(e:Endpoint {route: $route})
            WITH upstream, min(length(path)) AS hops
            RETURN
                labels(upstream) AS labels,
                coalesce(upstream.name, upstream.route) AS name,
                coalesce(upstream.file, upstream.table, upstream.schema, '') AS location,
                hops
            ORDER BY hops ASC, name ASC
            """,
            {"route": route},
        )
        return [
            {
                "type": row["labels"][0] if row["labels"] else "Unknown",
                "name": row["name"],
                "location": row["location"],
                "hops": row["hops"],
            }
            for row in rows
        ]
    finally:
        if hasattr(db, "close"):
            db.close()


def get_stats(db_path: str) -> dict:
    """Return node counts by label and relationship counts by type."""
    db = _connect(db_path)
    try:
        node_rows = list(
            db.execute(
                "MATCH (n) RETURN labels(n) AS labels, count(n) AS count ORDER BY count DESC"
            )
        )
        edge_rows = list(
            db.execute(
                "MATCH ()-[r]->() RETURN type(r) AS rel_type, count(r) AS count ORDER BY count DESC"
            )
        )
        return {
            "nodes": [
                {
                    "label": r["labels"][0] if r["labels"] else "Unknown",
                    "count": r["count"],
                }
                for r in node_rows
            ],
            "relationships": [
                {"type": r["rel_type"], "count": r["count"]} for r in edge_rows
            ],
        }
    finally:
        if hasattr(db, "close"):
            db.close()


def export_viz_html(
    db_path: str,
    output_path: str = "lineage_graph.html",
    column_name: str | None = None,
) -> str:
    """Export the full lineage graph (or a single column's blast radius) to an interactive HTML file."""
    db = _connect(db_path)
    try:
        if column_name:
            result = db.execute(
                """
                MATCH p = (c:Column {name: $col_name})
                    -[:FEEDS_INTO|PRODUCES|USED_BY_MODEL|SERVED_BY*1..6]->()
                RETURN p
                """,
                {"col_name": column_name},
            )
        else:
            result = db.execute("MATCH p = ()-[r]->() RETURN p")

        graph = to_visualization_graph(result)
        rendered = graph.render(height="800px")
        html = rendered.data if hasattr(rendered, "data") else str(rendered)
        out = Path(output_path)
        out.write_text(html, encoding="utf-8")
        return str(out.resolve())
    finally:
        if hasattr(db, "close"):
            db.close()
