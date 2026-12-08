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
