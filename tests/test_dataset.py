import pandas as pd
import pytest

from pramana.data_ops.ingest import Dataset

def test_profile_is_built_automatically():
    df = pd.DataFrame({"team": ["a", "a", "b"], "pay": [10, 20, 30]})

    profile = Dataset("staff", df).profile

    assert profile["row_count"] == 3
    team, pay = profile["columns"]
    assert team["top_values"][0] == {"value": "a", "count": 2}
    assert pay["stats"]["mean"] == 20


def test_empty_data_is_rejected():
    with pytest.raises(ValueError):
        Dataset("empty", pd.DataFrame())


def test_from_csv_uses_the_file_name(tmp_path):
    path = tmp_path / "sales.csv"
    path.write_text("amount\n5\n")

    assert Dataset.from_csv(path).name == "sales"
