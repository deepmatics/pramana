from types import SimpleNamespace as Fake

import pandas as pd

from pramana.agents.analyst import ask_agent
from pramana.data_ops.ingest import Dataset


class FakeClient:
    """Stands in for Claude: returns prepared replies, so tests cost nothing."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.messages = self  # so that client.messages.create(...) works

    def create(self, **request):
        self.last_request = request
        return self.replies.pop(0)


def reply(content, stop_reason):
    usage = Fake(input_tokens=1, output_tokens=1)
    return Fake(stop_reason=stop_reason, content=content, model="fake", usage=usage)


def text_reply(text, stop_reason="end_turn"):
    return reply([Fake(type="text", text=text)], stop_reason)


def dataset():
    return Dataset("staff", pd.DataFrame({"pay": [10, 20]}))


def test_runs_the_requested_tool_then_returns_the_answer():
    tool_call = Fake(type="tool_use", id="1", name="run_sql_query",
                     input={"sql": "SELECT SUM(pay) FROM tbl"})
    client = FakeClient(reply([tool_call], "tool_use"), text_reply("30"))

    answer, charts = ask_agent(dataset(), "Total pay?", client)

    assert answer == "30"
    assert charts == []
    # The last request holds: question, Claude's tool call, our result, and (later) the answer.
    result = client.last_request["messages"][2]["content"][0]
    assert result["tool_use_id"] == "1"
    assert not result["is_error"]


def test_cut_off_answers_are_flagged():
    client = FakeClient(text_reply("Partial", stop_reason="max_tokens"))

    answer, _ = ask_agent(dataset(), "?", client)

    assert "cut off" in answer
