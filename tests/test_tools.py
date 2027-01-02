import pandas as pd
import pytest

from pramana.tools import AnalysisSession


@pytest.fixture
def session():
    return AnalysisSession(pd.DataFrame({"team": ["a", "b"], "pay": [10, 20]}))


def test_select_query_works(session):
    output, is_error = session.run_tool("run_sql_query", {"sql": "SELECT SUM(pay) AS total FROM tbl"})

    assert not is_error
    assert '"total"' in output


@pytest.mark.parametrize("sql", [
    "SELECT * FROM read_text('pyproject.toml')",  # reading a file
    "SELECT 1; SELECT 2",                         # two statements
    "DROP TABLE tbl",                             # not a SELECT
    "COPY tbl TO 'stolen.csv'",                   # writing a file
])
def test_unsafe_queries_are_refused(session, sql):
    _, is_error = session.run_tool("run_sql_query", {"sql": sql})

    assert is_error


def test_chart_from_last_result(session):
    _, sql_error = session.run_tool("run_sql_query", {"sql": "SELECT team, pay FROM tbl"})
    assert not sql_error

    _, is_error = session.run_tool(
        "create_chart", {"chart_type": "bar", "x": "team", "y": "pay", "title": "Pay"}
    )

    assert not is_error
    assert len(session.charts) == 1


@pytest.mark.parametrize("name, arguments", [
    ("create_chart", {"chart_type": "bar"}),  # missing settings
    ("run_sql_query", {"sql": "SELECT nope FROM tbl"}),
    ("delete_everything", {}),
])
def test_bad_tool_calls_return_an_error_instead_of_crashing(session, name, arguments):
    _, is_error = session.run_tool(name, arguments)

    assert is_error
