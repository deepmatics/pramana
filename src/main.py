import pandas as pd
import duckdb
from src.schemas import StructuredData
import json
df = StructuredData(name = "attrition_data", df = 'data/employee_attrition.csv')

