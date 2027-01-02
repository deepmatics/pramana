"""The BI analyst agent loop: ask Claude, run requested tools, repeat until answered.

Each step is traced with the Langfuse SDK, which works with any LLM provider.
If the Langfuse keys are not set, tracing does nothing and the agent works as usual.
"""

from pathlib import Path

import anthropic
import plotly.graph_objects as go
import yaml
from langfuse import get_client

from pramana.data_ops import Dataset
from pramana.tools import AnalysisSession, get_tools
from pramana.utils import get_project_root, load_yaml

root = get_project_root()
cfg = load_yaml(root / "src" / "pramana" / "config.yaml", as_namespace=True)

# "summarized" returns a readable summary of Claude's thinking; by default the text is empty.
THINKING = {"type": "adaptive", "display": "summarized"}

PROMPT_FILE = Path(__file__).with_name("prompts.yaml")
MODEL = cfg.claude.model
MAX_TOKENS = cfg.claude.max_tokens
MAX_TURNS = cfg.claude.max_turns
TABLE_NAME = cfg.sql.table_name
ANALYST_TOOLS = get_tools("analyst")


def ask_agent(
    dataset: Dataset,
    question: str,
    client: anthropic.Anthropic | None = None,  # tests pass in a fake one
) -> tuple[str, list[go.Figure]]:
    """Answer a question about the dataset. Returns (answer text, charts)."""
    # open_telemetry=False: the SDK's own tracing would record every call a second time.
    client = client or anthropic.Anthropic(open_telemetry=False)
    session = AnalysisSession(dataset.df)

    # The outermost step of the trace: the question goes in, the answer comes out.
    with get_client().start_as_current_observation(
        as_type="agent",
        name="answer-data-question",
        input=question,
        metadata={"dataset": dataset.name},
    ) as trace:
        answer = _run_loop(client, session, _build_system_prompt(dataset), question)
        trace.update(output=answer)

    return answer, session.charts


def _run_loop(client, session: AnalysisSession, system_prompt: str, question: str) -> str:
    # The API has no memory, so we keep the conversation and send all of it each time.
    messages = [{"role": "user", "content": question}]

    for _ in range(MAX_TURNS):
        response = _call_claude(client, system_prompt, messages)
        messages.append({"role": "assistant", "content": response.content})

        # No tool requested means Claude has finished.
        if response.stop_reason != "tool_use":
            return _final_answer(response)

        messages.append({"role": "user", "content": _run_tools(session, response)})

    return "Reached maximum reasoning steps without completing the answer."


def _call_claude(client, system_prompt: str, messages: list[dict]):
    """One Claude call, traced. Another provider would get its own function like this one."""
    with get_client().start_as_current_observation(
        as_type="generation",
        name="generate-response",
        input=[{"role": "system", "content": system_prompt}, *messages],
        model_parameters={"max_tokens": MAX_TOKENS, "thinking": "adaptive, summarized"},
        metadata={"tools": ANALYST_TOOLS},
    ) as generation:
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            tools=ANALYST_TOOLS,
            messages=messages,
            thinking=THINKING,
        )
        generation.update(
            model=response.model,
            output={"role": "assistant", "content": response.content},
            usage_details={
                "input": response.usage.input_tokens,
                "output": response.usage.output_tokens,
            },
            metadata={"stop_reason": response.stop_reason},
        )
    return response


def _build_system_prompt(dataset: Dataset) -> str:
    """Load the prompt template from prompt.yaml and inject live dataset metadata."""
    with PROMPT_FILE.open(encoding="utf-8") as f:
        template = yaml.safe_load(f)["analyst"]["system_prompt"]

    column_metadata = ", ".join(
        f'{c["name"]} ({c["dtype"]})' for c in dataset.profile["columns"]
    )
    return template.format(
        dataset_name=dataset.name,
        table_name=TABLE_NAME,
        column_metadata=column_metadata,
    )


def _run_tools(session: AnalysisSession, response) -> list[dict]:
    """Run every tool Claude asked for and package the results to send back."""
    results = []
    for block in response.content:
        if block.type == "tool_use":
            with get_client().start_as_current_observation(
                as_type="tool", name=block.name, input=block.input
            ) as tool:
                output, is_error = session.run_tool(block.name, block.input)
                tool.update(output=output, level="ERROR" if is_error else "DEFAULT")
            results.append({
                "type": "tool_result",
                "tool_use_id": block.id,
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
