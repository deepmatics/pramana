from dotenv import load_dotenv
from langfuse import get_client

from pramana.agents import ask_agent
from pramana.data_ops import Dataset
from pramana.utils import get_project_root, load_yaml

QUESTION = "Compare attrition rate and average monthly income across departments, and plot a chart."

def main() -> None:
    load_dotenv()

    root = get_project_root()
    cfg = load_yaml(root / "src" / "pramana" / "config.yaml", as_namespace=True)

    DATASET = Dataset.from_csv(root / cfg.files.default_data_path)
    OUTPUT_DIR = root / cfg.files.output_dir

    try:
        answer, charts = ask_agent(DATASET, QUESTION)
    finally:
        get_client().flush()  # traces are sent in the background; wait, even after an error

    print(answer)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for number, chart in enumerate(charts):
        chart.write_html(OUTPUT_DIR / f"chart_{number}.html")

if __name__ == "__main__":
    main()
