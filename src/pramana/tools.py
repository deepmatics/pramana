"""The tools Claude can use: run a SQL query and draw a chart."""

import json

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from pramana.config import MAX_PREVIEW_ROWS, TABLE_NAME

CHART_TYPES = ["bar", "line", "scatter", "pie", "histogram"]

# What Claude is told about each tool. The names match the methods below.
TOOL_DEFINITIONS = [
    {
        "name": "run_sql_query",
        "description": f"Run a read-only DuckDB SQL SELECT query against table `{TABLE_NAME}` "
                       "to aggregate or filter data.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": f"Valid DuckDB SQL SELECT query referencing table `{TABLE_NAME}`.",
                },
            },
            "required": ["sql"],
        },
    },
    {
        "name": "create_chart",
        "description": "Render a chart using columns from the most recent `run_sql_query` output.",
        "input_schema": {
            "type": "object",
            "properties": {
                "chart_type": {"type": "string", "enum": CHART_TYPES},
                "x": {"type": "string", "description": "Column name for X-axis (or labels for pie)."},
                "y": {"type": "string", "description": "Numeric column name for Y-axis (or values for pie)."},
                "title": {"type": "string", "description": "Clear business title for the chart."},
                "color": {"type": "string", "description": "Optional grouping column name."},
            },
            "required": ["chart_type", "x", "y", "title"],
        },
    },
]


class AnalysisSession:
    """Remembers the last query result and the charts made while answering one question."""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.last_result: pd.DataFrame | None = None
        self.charts: list[go.Figure] = []

    def run_tool(self, name: str, arguments: dict) -> tuple[str, bool]:
        """Run the tool Claude asked for. Returns (message, is_error).

        Errors are returned, not raised, so Claude can read them and try again.
        """
        tools = {"run_sql_query": self.run_sql_query, "create_chart": self.create_chart}
        
        if name not in tools:
            return f"Unknown tool: {name}", True
        try:
            return tools[name](**arguments), False
        except Exception as error:
            return f"Error: {error}", True

    def run_sql_query(self, sql: str) -> str:
        """Run one SELECT query and return the result as JSON text."""
        
        with duckdb.connect(":memory:") as con:
            # Security: stop SQL from reading or writing files and URLs.
            con.execute("SET enable_external_access = false")
            con.register(TABLE_NAME, self.df)

            statements = con.extract_statements(sql)
            if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
                raise ValueError("Only a single SELECT (or WITH ... SELECT) query is permitted.")

            result = con.execute(sql).df()

        self.last_result = result
        if result.empty:
            return "Query returned 0 rows."

        # Send only the first rows back to Claude to keep the conversation small.
        preview = {
            "row_count": len(result),
            "columns": list(result.columns),
            "rows": result.head(MAX_PREVIEW_ROWS).to_dict(orient="records"),
        }
        return json.dumps(preview, default=str)

    def create_chart(
        self,
        chart_type: str,
        x: str,
        y: str,
        title: str,
        color: str | None = None,
    ) -> str:
        """Draw a chart from the last query result."""
        df = self.last_result
        if df is None or df.empty:
            raise ValueError("No query results available. Run run_sql_query first.")

        for column in (x, y, color):
            if column and column not in df.columns:
                raise ValueError(f"Column '{column}' is not in the last result: {list(df.columns)}.")

        if chart_type == "bar":
            figure = px.bar(df, x=x, y=y, color=color, title=title, barmode="group")
        elif chart_type == "line":
            figure = px.line(df, x=x, y=y, color=color, title=title, markers=True)
        elif chart_type == "scatter":
            figure = px.scatter(df, x=x, y=y, color=color, title=title)
        elif chart_type == "pie":
            figure = px.pie(df, names=x, values=y, title=title)
        elif chart_type == "histogram":
            figure = px.histogram(df, x=x, color=color, title=title)
        else:
            raise ValueError(f"Unsupported chart_type '{chart_type}'. Choose from {CHART_TYPES}.")

        figure.update_layout(template="plotly_white")
        self.charts.append(figure)
        return f"Success: Created {chart_type} chart titled '{title}'."
