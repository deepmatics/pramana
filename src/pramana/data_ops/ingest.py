"""A table of data plus a summary (profile) that describes it."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Self
import pandas as pd
import duckdb
from pramana.data_ops.profiler import profile_table


@dataclass
class Dataset:
    name: str
    df: pd.DataFrame
    profile: dict = field(init=False)  # filled in automatically, see below

    def __post_init__(self) -> None:
        """Runs right after a Dataset is created."""
        if self.df.empty:
            raise ValueError("The dataset has no rows.")
        self.profile = profile_table(self.df, self.name)

    @classmethod
    def from_csv(cls, path: str | Path) -> Self:
        path = Path(path)
        return cls(name=path.stem, df=pd.read_csv(path))

    @classmethod
    def from_parquet(cls, path: str | Path) -> Self:
        path = Path(path)
        return cls(name=path.stem, df=pd.read_parquet(path))

    @classmethod
    def from_sql(cls, query: str, db_path: str = ":memory:", name: str = "sql_query") -> Self:
        with duckdb.connect(db_path) as con:
            df = con.execute(query).df()
        return cls(name=name, df=df) 
