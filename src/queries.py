from pathlib import Path
import relate
from relate.viz import to_visualization_graph


def _connect(db_path: str):
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"Database '{db_path}' not found. Run 'python -m src.cli scan' first."
        )
    return relate.connect(db_path)
