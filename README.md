# Impact Graph
In real ML projects, data flows through a chain: a raw database column feeds into a SQL or Python transform, which creates a feature, which trains an ML model, which powers a live API endpoint. If an engineer renames or drops one raw column, downstream models and APIs silently break.

## impact-graph or lineage relate

An embedded, zero-server ML & Data Pipeline "Blast Radius" engine powered by Relate by Neo4j—giving engineers and AI coding agents instant multi-hop impact analysis before breaking production.

## Use case

Every data and ML engineer has broken a downstream model or live API by renaming or dropping a raw database column. In modern pipelines, a single field flows through SQL transforms, Python feature functions, ML training scripts, and REST inference endpoints across multiple files.

`impact-graph` solves this by statically scanning SQL and Python pipeline files into a connected lineage graph so both humans (via CLI and interactive graph) and AI coding agents (via Relate's built-in MCP server) can answer *"What breaks if I change this column?"* in milliseconds.

**Relationships that matter:**
- `(:SourceTable)-[:HAS_COLUMN]->(:Column)`
- `(:Column)-[:FEEDS_INTO]->(:Transform)`
- `(:Transform)-[:PRODUCES]->(:Column)`
- `(:Column)-[:USED_BY_MODEL]->(:Model)`
- `(:Model)-[:SERVED_BY]->(:Endpoint)`

## How it uses Relate

- **Mode:** single file (`./data/lineage.rl`)
- **Why this mode:** A single `.rl` file commits cleanly into Git with zero Docker, cloud accounts, or external servers to manage. Judges can clone the repo and immediately run Cypher queries, CLI impact checks, or connect an AI agent via MCP without re-ingesting anything.
- **What the graph models:** End-to-end ML data lineage across 5 node types (`SourceTable`, `Column`, `Transform`, `Model`, `Endpoint`) and 5 directed relationship types, enabling multi-hop downstream blast-radius queries (`*1..6`) and upstream root-cause traces from live API endpoints back to raw tables.

## Setup and run

### Prerequisites
- Python 3.9+
- [Relate CLI](https://relatedb.ai/docs/get-started/install) (optional for direct CLI queries and MCP agent mode)

### Install
```bash
git clone [https://github.com/](https://github.com/)<your-username>/impact-graph.git
cd impact-graph
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt