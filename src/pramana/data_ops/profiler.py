"""Summarise a table so Claude knows what is in it without seeing every row."""

from itertools import combinations

import duckdb
import pandas as pd

from pramana.utils import get_project_root, load_yaml

CONFIG_FILE = get_project_root() / "src" / "pramana" / "config.yaml"
TABLE_NAME = load_yaml(CONFIG_FILE, as_namespace=True).sql.table_name

NUMERIC_TYPES = (
    "TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT",
    "UTINYINT", "USMALLINT", "UINTEGER", "UBIGINT", "UHUGEINT",
    "FLOAT", "DOUBLE", "DECIMAL",
)
MAX_CATEGORIES = 25       # up to this many distinct values, a column is treated as a category
STRONG_CORRELATION = 0.5  # how strong a relationship must be before we report it


def profile_table(df: pd.DataFrame, table_name: str) -> dict:
    """Return the row count, a summary of each column and the strong correlations."""
    with duckdb.connect(":memory:") as con:
        con.register(TABLE_NAME, df)
        # SUMMARIZE is a DuckDB command that returns one row of statistics per column.
        summary = con.execute(f"SUMMARIZE SELECT * FROM {TABLE_NAME}").df()
        columns = [_profile_column(con, stats) for _, stats in summary.iterrows()]
        numeric_columns = [col["name"] for col in columns if "stats" in col]

        return {
            "table_name": table_name,
            "row_count": len(df),
            "columns": columns,
            "strong_correlations": _find_correlations(con, numeric_columns),
        }


def _profile_column(con: duckdb.DuckDBPyConnection, stats: pd.Series) -> dict:
    """Describe one column, using its row from SUMMARIZE."""
    name = stats["column_name"]
    dtype = stats["column_type"]
    unique_count = int(stats["approx_unique"]) if pd.notna(stats["approx_unique"]) else 0

    info = {
        "name": name,
        "dtype": dtype,
        "unique_count": unique_count,
        "null_pct": _round(stats["null_percentage"], 2) or 0.0,
        "min": str(stats["min"]) if pd.notna(stats["min"]) else None,
        "max": str(stats["max"]) if pd.notna(stats["max"]) else None,
    }

    # "DECIMAL(18,3)" -> "DECIMAL"
    if dtype.split("(")[0] in NUMERIC_TYPES:
        info["stats"] = {
            "mean": _round(stats["avg"], 4),
            "std": _round(stats["std"], 4),
            "q25": str(stats["q25"]),
            "median": str(stats["q50"]),
            "q75": str(stats["q75"]),
        }

    # Few distinct values: show the most common ones. Many: show a few examples.
    if 0 < unique_count <= MAX_CATEGORIES:
        info["top_values"] = _top_values(con, name)
    else:
        info["sample_values"] = _sample_values(con, name)

    if dtype.startswith(("DATE", "TIMESTAMP")):
        info["span_days"] = _span_in_days(con, name)

    return info


def _top_values(con: duckdb.DuckDBPyConnection, column: str) -> list[dict]:
    col = _quote(column)
    rows = con.execute(
        f"SELECT {col}, COUNT(*) FROM {TABLE_NAME} "
        f"WHERE {col} IS NOT NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 10"
    ).fetchall()
    return [{"value": str(value), "count": int(count)} for value, count in rows]


def _sample_values(con: duckdb.DuckDBPyConnection, column: str) -> list[str]:
    col = _quote(column)
    rows = con.execute(
        f"SELECT DISTINCT {col} FROM {TABLE_NAME} WHERE {col} IS NOT NULL LIMIT 5"
    ).fetchall()
    return [str(row[0]) for row in rows]


def _span_in_days(con: duckdb.DuckDBPyConnection, column: str) -> int:
    col = _quote(column)
    query = f"SELECT DATE_DIFF('day', MIN({col}), MAX({col})) FROM {TABLE_NAME}"
    days = con.execute(query).fetchone()[0]
    return int(days) if days is not None else 0


def _find_correlations(con: duckdb.DuckDBPyConnection, columns: list[str]) -> list[dict]:
    """Check every pair of numeric columns and keep the strongly related ones."""
    strong = []
    for x, y in combinations(columns, 2):
        query = f"SELECT CORR({_quote(x)}, {_quote(y)}) FROM {TABLE_NAME}"
        r = con.execute(query).fetchone()[0]
        if r is not None and pd.notna(r) and abs(r) >= STRONG_CORRELATION:
            strong.append({"col_x": x, "col_y": y, "pearson_r": round(float(r), 3)})
    return strong


def _quote(column: str) -> str:
    """Wrap a column name in quotes so SQL accepts spaces and odd characters."""
    escaped = column.replace('"', '""')
    return f'"{escaped}"'


def _round(value, digits: int) -> float | None:
    """Round a number, or return None if the value is missing."""
    return round(float(value), digits) if pd.notna(value) else None
