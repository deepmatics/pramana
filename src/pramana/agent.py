"""The agent loop: ask Claude, run the tools it requests, repeat until it answers."""

import anthropic
import plotly.graph_objects as go

from pramana.config import MAX_TOKENS, MAX_TURNS, MODEL, TABLE_NAME
from pramana.dataset import Dataset
from pramana.tools import TOOL_DEFINITIONS, AnalysisSession


def ask_agent(
    dataset: Dataset,
    question: str,
    client: anthropic.Anthropic | None = None,  # tests pass in a fake one
    ) -> tuple[str, list[go.Figure]]:
    
    """Answer a question about the dataset. Returns (answer text, charts)."""
    client = client or anthropic.Anthropic()
    session = AnalysisSession(dataset.df)
    system_prompt = _build_system_prompt(dataset)

    # The API has no memory, so we keep the conversation and send all of it each time.
    messages = [{"role": "user", "content": question}]

    for _ in range(MAX_TURNS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})

        # No tool requested means Claude has finished.
        if response.stop_reason != "tool_use":
            return _final_answer(response), session.charts

        messages.append({"role": "user", "content": _run_tools(session, response)})

    return "Reached maximum reasoning steps without completing the answer.", session.charts


def _build_system_prompt(dataset: Dataset) -> str:
    """The standing instructions Claude receives with every call."""
    # Only names and types are sent, to use fewer tokens than the full profile.
    column_metadata = ", ".join(f'{c["name"]} ({c["dtype"]})' for c in dataset.profile["columns"])

    return f"""You are a senior Business Intelligence analyst. You answer questions about the dataset `{dataset.name}` (accessible in SQL as table `{TABLE_NAME}`).

    COLUMNS: {column_metadata}

    RULES:
    1. Always call `run_sql_query` first to compute exact numbers. Never estimate or calculate mentally.
    2. Always quote column names with double quotes (e.g., "MonthlyIncome") in SQL.
    3. Aggregate data to <= 30 rows before calling `create_chart`.
    4. Whenever the user asks for a visual, trend, breakdown, or comparison, call `create_chart` after querying.
    5. End with a concise, executive summary citing the exact numbers returned by your query."""


def _run_tools(session: AnalysisSession, response) -> list[dict]:
    """Run every tool Claude asked for and package the results to send back."""
    results = []
    for block in response.content:
        if block.type == "tool_use":
            output, is_error = session.run_tool(block.name, block.input)
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,  # tells Claude which request this answers
                "content": output,
                "is_error": is_error,
            })
    return results


def _final_answer(response) -> str:
    """Join the text parts of Claude's reply, and say so if it was cut off."""
    text = "\n".join(block.text for block in response.content if block.type == "text")
    if response.stop_reason == "max_tokens":
        text += "\n\n_(This answer was cut off because it reached the length limit.)_"
    return text
