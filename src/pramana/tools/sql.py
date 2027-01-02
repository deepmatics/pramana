import json
import duckdb

from pramana.tools.session import AnalysisSession, register_tool
from pramana.utils import get_project_root, load_yaml

CONFIG_FILE = get_project_root() / "src" / "pramana" / "config.yaml"
_cfg = load_yaml(CONFIG_FILE, as_namespace=True)

SQL_SCHEMA = {
    "name": "run_sql_query",
    "description": (
        f"Run a read-only DuckDB SQL SELECT query against table `{_cfg.sql.table_name}` "
        "to aggregate or filter data."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {
                "type": "string",
                "description": f"Valid DuckDB SQL SELECT query referencing table `{_cfg.sql.table_name}`.",
            },
        },
        "required": ["sql"],
    },
}

@register_tool(SQL_SCHEMA, agents=["analyst"])
def run_sql_query(session: AnalysisSession, sql: str) -> str:
    """Run one read-only SELECT query and store the result on `session`."""
    cfg = load_yaml(CONFIG_FILE, as_namespace=True)

    with duckdb.connect(":memory:") as con:
        con.execute("SET enable_external_access = false")
        con.register(cfg.sql.table_name, session.df)

        statements = con.extract_statements(sql)
        if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
            raise ValueError("Only a single SELECT (or WITH ... SELECT) query is permitted.")

        result = con.execute(sql).df()

    session.last_result = result
    if result.empty:
        return "Query returned 0 rows."

    preview = {
        "row_count": len(result),
        "columns": list(result.columns),
        "rows": result.head(cfg.sql.max_preview_rows).to_dict(orient="records"),
    }
    return json.dumps(preview, default=str)
