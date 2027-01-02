import plotly.express as px
from pramana.tools.session import AnalysisSession, register_tool

CHART_TYPES = ["bar", "line", "scatter", "pie", "histogram"]

CHART_SCHEMA = {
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
}

@register_tool(CHART_SCHEMA, agents=["analyst"])
def create_chart(
    session: AnalysisSession,
    chart_type: str,
    x: str,
    y: str,
    title: str,
    color: str | None = None,
) -> str:
    """Draw a chart from `session.last_result` and append it to `session.charts`."""
    df = session.last_result
    if df is None or df.empty:
        raise ValueError("No query results available. Run run_sql_query first.")

    for column in (x, y, color):
        if column and column not in df.columns:
            raise ValueError(f"Column '{column}' is not in the last result: {list(df.columns)}.")

    builders = {
        "bar": lambda: px.bar(df, x=x, y=y, color=color, title=title, barmode="group"),
        "line": lambda: px.line(df, x=x, y=y, color=color, title=title, markers=True),
        "scatter": lambda: px.scatter(df, x=x, y=y, color=color, title=title),
        "pie": lambda: px.pie(df, names=x, values=y, title=title),
        "histogram": lambda: px.histogram(df, x=x, color=color, title=title),
    }

    if chart_type not in builders:
        raise ValueError(f"Unsupported chart_type '{chart_type}'. Choose from {CHART_TYPES}.")

    figure = builders[chart_type]()
    figure.update_layout(template="plotly_white")
    session.charts.append(figure)
    return f"Success: Created {chart_type} chart titled '{title}'."
