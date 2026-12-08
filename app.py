from pathlib import Path
import re
import streamlit as st
import streamlit.components.v1 as components
import relate
from relate.viz import to_visualization_graph

from src.queries import get_blast_radius, get_stats, get_upstream
from src.scanner import build_lineage_graph

DB_PATH = "data/lineage.rl"

st.set_page_config(
    page_title="Impact Graph — ML Lineage Blast Radius",
    page_icon="🕸️",
    layout="wide",
)

# Ensure the persistent Relate store exists
if not Path(DB_PATH).exists():
    build_lineage_graph(pipeline_dir="sample_pipeline", db_path=DB_PATH)


def run_cypher(query: str, params: dict | None = None):
    db = relate.connect(DB_PATH)
    try:
        return list(db.execute(query, params or {}))
    finally:
        if hasattr(db, "close"):
            db.close()


def render_viz_query(query: str, params: dict | None = None, height: int = 560):
    db = relate.connect(DB_PATH)
    try:
        result = db.execute(query, params or {})
        graph = to_visualization_graph(result)
        rendered = graph.render(height=f"{height - 20}px")
        html = rendered.data if hasattr(rendered, "data") else str(rendered)
        components.html(html, height=height, scrolling=True)
    finally:
        if hasattr(db, "close"):
            db.close()
