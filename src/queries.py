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
