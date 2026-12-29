from pydantic import BaseModel, ConfigDict, field_validator
import pandas as pd
from pathlib import Path
from typing import Any

class StructuredData(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    df: pd.DataFrame

    @field_validator("df", mode="before")
    @classmethod
    def load_if_path(cls, v: Any) -> Any: 
        if isinstance(v, (str, Path)):
            return pd.read_csv(v)
        return v

    @field_validator("df")
    @classmethod
    def check_not_empty(cls, v: pd.DataFrame) -> pd.DataFrame:
        if v.empty:
            raise ValueError("DataFrame cannot be empty")
        return v
