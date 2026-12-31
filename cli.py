"""Ask one question from the command line:  uv run python cli.py"""

from dotenv import load_dotenv
from langfuse import get_client

from pramana.agent import ask_agent
from pramana.config import DEFAULT_DATA_PATH, OUTPUT_DIR
from pramana.dataset import Dataset

QUESTION = "Compare attrition rate and salary hike pct across key employee groups, and plot a chart."


def main() -> None:
    load_dotenv()  # must run before anything uses Langfuse: its keys are in .env
    dataset = Dataset.from_csv(DEFAULT_DATA_PATH)
    try:
        answer, charts = ask_agent(dataset, QUESTION)
    finally:
        get_client().flush()  # traces are sent in the background; wait, even after an error

    print(answer)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for number, chart in enumerate(charts):
        chart.write_html(OUTPUT_DIR / f"chart_{number}.html")


if __name__ == "__main__":
    main()
