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


# Header
st.title("🕸️ Impact Graph: ML & Data Pipeline Blast Radius")
st.caption(
    "Embedded, zero-server lineage engine powered by **Relate by Neo4j** (`data/lineage.rl`) — "
    "instant multi-hop impact analysis for engineers and AI coding agents."
)

# Top KPI row
stats = get_stats(DB_PATH)
node_map = {n["label"]: n["count"] for n in stats["nodes"]}
total_nodes = sum(node_map.values())
total_edges = sum(e["count"] for e in stats["relationships"])

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Total Nodes", total_nodes)
c2.metric("Relationships", total_edges)
c3.metric("Columns Tracked", node_map.get("Column", 0))
c4.metric("ML Models", node_map.get("Model", 0))
c5.metric("Live Endpoints", node_map.get("Endpoint", 0))

# Fetch dropdown options directly from Relate
all_columns = [
    r["name"]
    for r in run_cypher("MATCH (c:Column) RETURN DISTINCT c.name AS name ORDER BY name")
]
all_endpoints = [
    r["route"]
    for r in run_cypher("MATCH (e:Endpoint) RETURN DISTINCT e.route AS route ORDER BY route")
]

tab_blast, tab_upstream, tab_cypher = st.tabs(
    ["💥 Blast Radius Explorer", "🔍 Upstream Endpoint Trace", "⚡ Live Cypher & Full Graph"]
)

# --- TAB 1: BLAST RADIUS ---
with tab_blast:
    default_idx = all_columns.index("usd_rate") if "usd_rate" in all_columns else 0
    selected_col = st.selectbox(
        "Select a column to simulate dropping or renaming:",
        all_columns,
        index=default_idx,
    )

    results = get_blast_radius(DB_PATH, selected_col)

    if not results:
        st.info(f"No downstream dependencies found for `{selected_col}` (Risk Level: LOW).")
    else:
        models = [r["name"] for r in results if r["type"] == "Model"]
        endpoints = [r["name"] for r in results if r["type"] == "Endpoint"]

        if endpoints:
            st.error(
                f"**HIGH RISK** — Changing `{selected_col}` impacts **{len(models)} ML model(s)** "
                f"({', '.join(models)}) and **{len(endpoints)} live endpoint(s)** ({', '.join(endpoints)})."
            )
        elif models:
            st.warning(
                f"**MEDIUM RISK** — Changing `{selected_col}` impacts **{len(models)} ML model(s)** ({', '.join(models)})."
            )
        else:
            st.success(f"**LOW RISK** — No production models or live endpoints impacted by `{selected_col}`.")

        left, right = st.columns([1, 1.3])
        with left:
            st.subheader("Downstream Impact Table")
            st.dataframe(results, use_container_width=True, hide_index=True)
            with st.expander("View Cypher Query Executed"):
                st.code(
                    f"""MATCH path = (c:Column {{name: '{selected_col}'}})
    -[:FEEDS_INTO|PRODUCES|USED_BY_MODEL|SERVED_BY*1..6]->(downstream)
WITH downstream, min(length(path)) AS hops
RETURN labels(downstream) AS labels,
       coalesce(downstream.name, downstream.route) AS name,
       coalesce(downstream.file, downstream.table, '') AS location,
       hops
ORDER BY hops ASC, name ASC""",
                    language="cypher",
                )
        with right:
            st.subheader("Interactive Blast-Radius Graph")
            render_viz_query(
                """
                MATCH p = (c:Column {name: $col_name})
                    -[:FEEDS_INTO|PRODUCES|USED_BY_MODEL|SERVED_BY*1..6]->()
                RETURN p
                """,
                {"col_name": selected_col},
                height=520,
            )

# --- TAB 2: UPSTREAM TRACE ---
with tab_upstream:
    selected_ep = st.selectbox("Select a live API endpoint to trace backwards:", all_endpoints)
    up_results = get_upstream(DB_PATH, selected_ep)

    left, right = st.columns([1, 1.3])
    with left:
        st.subheader(f"Upstream Dependencies for `{selected_ep}`")
        st.dataframe(up_results, use_container_width=True, hide_index=True)
    with right:
        st.subheader("Interactive Upstream Lineage")
        render_viz_query(
            """
            MATCH p = ()-[:HAS_COLUMN|FEEDS_INTO|PRODUCES|USED_BY_MODEL|SERVED_BY*1..6]->(e:Endpoint {route: $route})
            RETURN p
            """,
            {"route": selected_ep},
            height=520,
        )

# --- TAB 3: LIVE CYPHER PLAYGROUND & FULL GRAPH ---
with tab_cypher:
    st.subheader("Full Lineage Graph (`data/lineage.rl`)")
    render_viz_query("MATCH p = ()-[r]->() RETURN p", height=520)

    st.subheader("Run a Read-Only Cypher Query")
    default_query = (
        "MATCH (t:SourceTable)-[:HAS_COLUMN]->(c:Column)\n"
        "RETURN t.name AS source_table, c.name AS column_name, c.dtype AS dtype\n"
        "ORDER BY source_table, column_name"
    )
    user_query = st.text_area("Cypher query (read-only):", value=default_query, height=110)

    if st.button("Run Cypher Query", type="primary"):
        if re.search(r"\b(CREATE|DELETE|DETACH|SET|MERGE|REMOVE|DROP)\b", user_query, re.IGNORECASE):
            st.error("Read-only mode: write operations are disabled in the public explorer.")
        else:
            try:
                rows = run_cypher(user_query)
                if rows:
                    st.dataframe(rows, use_container_width=True)
                else:
                    st.info("Query returned 0 rows.")
            except Exception as exc:
                st.error(f"Cypher error: {exc}")
