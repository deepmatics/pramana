"""A table of data plus a summary (profile) that describes it."""

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from pramana.profiler import profile_table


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
    def from_csv(cls, path: str | Path) -> "Dataset":
        """Load a CSV file. The file name (without .csv) becomes the dataset name."""
        path = Path(path)
        return cls(name=path.stem, df=pd.read_csv(path))
