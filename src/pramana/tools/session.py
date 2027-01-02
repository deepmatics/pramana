from collections.abc import Callable
import pandas as pd
import plotly.graph_objects as go

TOOL_REGISTRY: dict[str, Callable] = {}
_ALL_TOOLS: list[tuple[dict, set[str] | None]] = []

def register_tool(schema: dict, agents: list[str] | None = None) -> Callable:
    """Register a tool's schema and handler, optionally scoped to specific agents."""
    def decorator(func: Callable) -> Callable:
        # Python's @ syntax automatically passes the decorated function as `func`.
        # Map the tool's string name to the function for execution, expose its schema to Claude, and return it unchanged.
        TOOL_REGISTRY[schema["name"]] = func
        _ALL_TOOLS.append((schema, set(agents) if agents else None))
        return func
    return decorator

def get_tools(agent_name: str | None = None) -> list[dict]:
    """Return tool schemas allowed for `agent_name` (or all tools if None)."""
    return [
        schema
        for schema, allowed in _ALL_TOOLS
        if allowed is None or agent_name in allowed
    ]

TOOL_DEFINITIONS = get_tools()

class AnalysisSession:
    """Remembers the last query result and the charts made while answering one question."""

    def __init__(self, df: pd.DataFrame):
        self.df = df
        self.last_result: pd.DataFrame | None = None
        self.charts: list[go.Figure] = []

    def run_tool(self, name: str, arguments: dict) -> tuple[str, bool]:
        """Run the tool Claude asked for. Returns (message, is_error)."""
        if name not in TOOL_REGISTRY:
            return f"Unknown tool: {name}", True
        try:
            return TOOL_REGISTRY[name](self, **arguments), False
        except Exception as error:
            return f"Error: {error}", True
