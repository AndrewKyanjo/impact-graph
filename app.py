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
