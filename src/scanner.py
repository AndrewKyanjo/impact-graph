import ast
import os
import re
from pathlib import Path
import relate


def parse_raw_tables(sql_path: Path):
    """Extract SourceTable and Column definitions from CREATE TABLE statements."""
    text = sql_path.read_text(encoding="utf-8")
    tables = []
    pattern = re.compile(
        r"CREATE\s+TABLE\s+(?:(\w+)\.)?(\w+)\s*\((.*?)\);",
        re.IGNORECASE | re.DOTALL,
    )
    for schema, table_name, body in pattern.findall(text):
        schema = schema or "public"
        cols = []
        for line in body.splitlines():
            line = line.strip().rstrip(",")
            if not line:
                continue
            parts = line.split()
            if len(parts) >= 2:
                cols.append({"name": parts[0], "dtype": parts[1]})
        tables.append({"name": table_name, "schema": schema, "columns": cols})
    return tables


def parse_sql_transforms(sql_dir: Path):
    """Extract SQL Transform nodes and their input/output columns."""
    transforms = []
    for sql_file in sql_dir.glob("*.sql"):
        text = sql_file.read_text(encoding="utf-8")
        name_match = re.search(r"--\s*TRANSFORM:\s*(\w+)", text)
        in_match = re.search(r"--\s*INPUTS:\s*(.+)", text)
        out_match = re.search(r"--\s*OUTPUTS:\s*(.+)", text)
        if not name_match:
            continue

        inputs = (
            [c.strip().split(".")[-1] for c in in_match.group(1).split(",")]
            if in_match
            else []
        )
        outputs = (
            [c.strip().split(".")[-1] for c in out_match.group(1).split(",")]
            if out_match
            else []
        )
        transforms.append(
            {
                "name": name_match.group(1),
                "file": sql_file.as_posix(),
                "type": "sql",
                "inputs": inputs,
                "outputs": outputs,
            }
        )
    return transforms


def parse_python_features(py_path: Path):
    """Use Python's AST module to extract feature transform functions and column lineage."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    transforms = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            inputs, outputs = [], []
            for stmt in node.body:
                if isinstance(stmt, ast.Assign):
                    for target in stmt.targets:
                        if (
                            isinstance(target, ast.Name)
                            and target.id == "INPUT_COLUMNS"
                        ):
                            inputs = ast.literal_eval(stmt.value)
                        elif (
                            isinstance(target, ast.Name)
                            and target.id == "OUTPUT_COLUMNS"
                        ):
                            outputs = ast.literal_eval(stmt.value)
            if inputs or outputs:
                transforms.append(
                    {
                        "name": node.name,
                        "file": py_path.as_posix(),
                        "type": "python",
                        "inputs": inputs,
                        "outputs": outputs,
                    }
                )
    return transforms


def parse_ast_constant(py_path: Path, var_name: str):
    """Safely extract a top-level list/dict constant (like MODELS or ENDPOINTS) using AST."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == var_name:
                    return ast.literal_eval(node.value)
    return []


def build_lineage_graph(
    pipeline_dir: str = "sample_pipeline", db_path: str = "data/lineage.rl"
):
    """Scan the pipeline directory and populate the Relate single-file graph."""
    base = Path(pipeline_dir)
    os.makedirs(Path(db_path).parent, exist_ok=True)

    db = relate.connect(db_path)
    try:
        # Clear existing graph so re-scans stay clean and deterministic
        db.execute("MATCH (n) DETACH DELETE n")

        # 1. Raw Source Tables & Columns
        raw_sql = base / "sql" / "raw_tables.sql"
        if raw_sql.exists():
            for table in parse_raw_tables(raw_sql):
                db.execute(
                    "MERGE (t:SourceTable {name: $name}) SET t.schema = $schema",
                    {"name": table["name"], "schema": table["schema"]},
                )
                for col in table["columns"]:
                    db.execute(
                        """
                        MATCH (t:SourceTable {name: $table})
                        MERGE (c:Column {name: $col})
                        SET c.table = $table, c.dtype = $dtype
                        MERGE (t)-[:HAS_COLUMN]->(c)
                        """,
                        {
                            "table": table["name"],
                            "col": col["name"],
                            "dtype": col["dtype"],
                        },
                    )

        # 2. SQL + Python Transforms
        transforms = parse_sql_transforms(base / "sql")
        features_py = base / "features.py"
        if features_py.exists():
            transforms.extend(parse_python_features(features_py))

        for tr in transforms:
            db.execute(
                "MERGE (t:Transform {name: $name}) SET t.file = $file, t.type = $type",
                {"name": tr["name"], "file": tr["file"], "type": tr["type"]},
            )
            for col_name in tr["inputs"]:
                db.execute(
                    """
                    MERGE (c:Column {name: $col})
                    WITH c
                    MATCH (t:Transform {name: $tr})
                    MERGE (c)-[:FEEDS_INTO]->(t)
                    """,
                    {"col": col_name, "tr": tr["name"]},
                )
            for col_name in tr["outputs"]:
                db.execute(
                    """
                    MERGE (c:Column {name: $col})
                    SET c.table = coalesce(c.table, $tr)
                    WITH c
                    MATCH (t:Transform {name: $tr})
                    MERGE (t)-[:PRODUCES]->(c)
                    """,
                    {"col": col_name, "tr": tr["name"]},
                )

        # 3. ML Models
        train_py = base / "train_model.py"
        if train_py.exists():
            for model in parse_ast_constant(train_py, "MODELS"):
                db.execute(
                    """
                    MERGE (m:Model {name: $name})
                    SET m.algorithm = $algorithm, m.artifact_path = $artifact_path, m.file = $file
                    """,
                    {
                        "name": model["name"],
                        "algorithm": model["algorithm"],
                        "artifact_path": model["artifact_path"],
                        "file": train_py.as_posix(),
                    },
                )
                for feat in model["features"]:
                    db.execute(
                        """
                        MERGE (c:Column {name: $feat})
                        WITH c
                        MATCH (m:Model {name: $model})
                        MERGE (c)-[:USED_BY_MODEL]->(m)
                        """,
                        {"feat": feat, "model": model["name"]},
                    )

        # 4. API Endpoints
        api_py = base / "api.py"
        if api_py.exists():
            for ep in parse_ast_constant(api_py, "ENDPOINTS"):
                db.execute(
                    """
                    MERGE (e:Endpoint {route: $route})
                    SET e.method = $method, e.service = $service, e.file = $file
                    WITH e
                    MATCH (m:Model {name: $model})
                    MERGE (m)-[:SERVED_BY]->(e)
                    """,
                    {
                        "route": ep["route"],
                        "method": ep["method"],
                        "service": ep["service"],
                        "file": api_py.as_posix(),
                        "model": ep["model"],
                    },
                )

        node_count = list(db.execute("MATCH (n) RETURN count(n) AS total"))[0]["total"]
        edge_count = list(db.execute("MATCH ()-[r]->() RETURN count(r) AS total"))[0][
            "total"
        ]
        print(
            f"Scanned '{pipeline_dir}' -> saved {node_count} nodes and {edge_count} relationships to '{db_path}'."
        )
    finally:
        if hasattr(db, "close"):
            db.close()


if __name__ == "__main__":
    build_lineage_graph()
