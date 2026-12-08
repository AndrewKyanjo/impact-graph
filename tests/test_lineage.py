from pathlib import Path
from src.scanner import build_lineage_graph
from src.queries import export_viz_html, get_blast_radius, get_stats, get_upstream


def test_end_to_end_lineage(tmp_path: Path):
    db_file = str(tmp_path / "test_lineage.rl")
    build_lineage_graph(pipeline_dir="sample_pipeline", db_path=db_file)

    # 1. Verify graph populated
    stats = get_stats(db_file)
    node_counts = {n["label"]: n["count"] for n in stats["nodes"]}
    assert node_counts["SourceTable"] == 3
    assert node_counts["Model"] == 2
    assert node_counts["Endpoint"] == 2

    # 2. credit_score impacts both models and both endpoints
    credit_impact = get_blast_radius(db_file, "credit_score")
    impacted_names = {item["name"] for item in credit_impact}
    assert "XGBoost_Fraud_v2" in impacted_names
    assert "LightGBM_CreditLimit_v1" in impacted_names
    assert "/v1/predict/fraud" in impacted_names
    assert "/v1/predict/credit-limit" in impacted_names

    # 3. usd_rate impacts fraud pipeline ONLY (not credit-limit)
    fx_impact = get_blast_radius(db_file, "usd_rate")
    fx_names = {item["name"] for item in fx_impact}
    assert "/v1/predict/fraud" in fx_names
    assert "/v1/predict/credit-limit" not in fx_names

    # 4. Upstream trace from /v1/predict/fraud reaches raw_transactions
    upstream = get_upstream(db_file, "/v1/predict/fraud")
    upstream_names = {item["name"] for item in upstream}
    assert "XGBoost_Fraud_v2" in upstream_names
    assert "raw_transactions" in upstream_names

    # 5. Interactive HTML visualization exports cleanly
    html_file = tmp_path / "graph.html"
    out = export_viz_html(db_file, output_path=str(html_file), column_name="usd_rate")
    assert Path(out).exists()
    assert html_file.stat().st_size > 100
