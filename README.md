# Pramana

A small business intelligence agent. Give it a CSV file, ask a question in plain English, and
Claude answers it by running SQL queries and drawing charts.

## Setup

1. Install [uv](https://docs.astral.sh/uv/).
2. Run `uv sync`.
3. Create a `.env` file containing `ANTHROPIC_API_KEY=your-key`.

## Run

```bash
uv run streamlit run app.py    # web app
uv run python -m pramana.cli   # one question from the command line
uv run pytest                  # tests (free, no API calls)
```

The command line and the web app's default dataset expect `data/input/employee_attrition.csv`.
Charts from the command line are saved in `data/output/`.

## How it works

1. The dataset is profiled: column types, missing values, typical values.
2. Your question and that profile are sent to Claude.
3. Claude asks to run SQL or draw a chart, and the code does it.
4. Step 3 repeats until Claude writes its answer.

## Where things are

| File | What it does |
|---|---|
| `app.py` | Web app |
| `src/pramana/cli.py` | Command-line entry point |
| `src/pramana/config.py` | Settings: model, limits, file paths |
| `src/pramana/dataset.py` | A table and its profile |
| `src/pramana/profiler.py` | Builds the profile |
| `src/pramana/agent.py` | The conversation loop with Claude |
| `src/pramana/tools.py` | The SQL and chart tools |

Read them in this order: `cli.py`, `dataset.py`, `agent.py`, `tools.py`.
