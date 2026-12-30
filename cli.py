"""Ask one question from the command line:  uv run python -m pramana.cli"""

from dotenv import load_dotenv

from pramana.agent import ask_agent
from pramana.config import DEFAULT_DATA_PATH, OUTPUT_DIR
from pramana.dataset import Dataset

QUESTION = "Compare attrition rate and average monthly income across departments, and plot a chart."


def main() -> None:
    load_dotenv()
    dataset = Dataset.from_csv(DEFAULT_DATA_PATH)
    answer, charts = ask_agent(dataset, QUESTION)

    print(answer)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for number, chart in enumerate(charts):
        chart.write_html(OUTPUT_DIR / f"chart_{number}.html")


if __name__ == "__main__":
    main()
