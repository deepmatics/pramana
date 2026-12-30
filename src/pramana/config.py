from pathlib import Path

# Claude
MODEL = "claude-haiku-5-5"
MAX_TOKENS = 15000 
MAX_TURNS = 6      

# SQL
TABLE_NAME = "tbl"
MAX_PREVIEW_ROWS = 50

# Files
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "input" / "employee_attrition.csv"
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
