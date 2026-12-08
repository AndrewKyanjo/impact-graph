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
