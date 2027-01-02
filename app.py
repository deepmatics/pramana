"""The web app:  uv run streamlit run app.py"""

from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from pramana.agents.analyst import ask_agent
from pramana.utils import get_project_root, load_yaml
from pramana.data_ops.ingest import Dataset

root = get_project_root()
cfg = load_yaml(root / "src" / "pramana" / "config.yaml", as_namespace=True)

DATASET = Dataset.from_csv(root / cfg.files.default_data_path)

# Streamlit runs this whole file again every time you click or type something.
# Anything that must survive those reruns is kept in st.session_state.


@st.cache_data(show_spinner="Profiling dataset with DuckDB...")
def build_dataset(name: str, df: pd.DataFrame) -> Dataset:
    """Cached, so the same data is only profiled once."""
    return Dataset(name, df)


def render_sidebar() -> Dataset | None:
    """Show the upload box and return the chosen dataset, if there is one."""
    st.header("1. Dataset Source")
    uploaded = st.file_uploader("Upload any CSV file", type=["csv"])

    if uploaded is not None:
        source_id = uploaded.file_id
        dataset = build_dataset(Path(uploaded.name).stem, pd.read_csv(uploaded))
    elif DEFAULT_DATA_PATH.exists():
        source_id = "default"
        st.info(f"Using default: `{DEFAULT_DATA_PATH.name}`")
        dataset = build_dataset(DEFAULT_DATA_PATH.stem, pd.read_csv(DEFAULT_DATA_PATH))
    else:
        source_id = None
        dataset = None

    # Start a fresh chat when the data changes, or when the button is clicked.
    if st.session_state.get("source_id") != source_id:
        st.session_state.source_id = source_id
        st.session_state.messages = []
    if st.button("Clear Chat History"):
        st.session_state.messages = []

    return dataset


def show_message(message: dict) -> None:
    """Draw one chat message and any charts that belong to it."""
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        for chart in message.get("charts", []):
            st.plotly_chart(chart, width="stretch")


def render_chat_tab(dataset: Dataset) -> None:
    for message in st.session_state.messages:
        show_message(message)

    question = st.chat_input(f"Ask a question or request a chart about '{dataset.name}'...")
    if not question:
        return

    user_message = {"role": "user", "content": question}
    st.session_state.messages.append(user_message)
    show_message(user_message)

    try:
        with st.spinner("Querying data & building visuals..."):
            answer, charts = ask_agent(dataset, question)
    except Exception as error:
        st.error(f"Agent Error: {error}")
        return

    reply = {"role": "assistant", "content": answer, "charts": charts}
    st.session_state.messages.append(reply)
    show_message(reply)


def render_profile_tab(dataset: Dataset) -> None:
    """Show the summary that is sent to Claude."""
    st.subheader(f"Profile Metadata: `{dataset.name}` ({dataset.profile['row_count']:,} rows)")
    st.dataframe(pd.DataFrame(dataset.profile["columns"]), width="stretch")
    with st.expander("View Full JSON Profile Context"):
        st.json(dataset.profile)


def render_preview_tab(dataset: Dataset) -> None:
    st.dataframe(dataset.df.head(100), width="stretch")


def main() -> None:
    load_dotenv()
    st.set_page_config(page_title="Pramana BI Agent", page_icon="📊", layout="wide")
    st.title("📊 Pramana — Autonomous Data Profiler & BI Agent")

    with st.sidebar:
        dataset = render_sidebar()

    if dataset is None:
        st.warning("Upload a CSV file in the sidebar to begin.")
        st.stop()

    chat_tab, profile_tab, preview_tab = st.tabs(
        ["💬 BI Analyst Chat", "🧬 Metadata Profile", "📄 Raw Data Preview"]
    )
    with chat_tab:
        render_chat_tab(dataset)
    with profile_tab:
        render_profile_tab(dataset)
    with preview_tab:
        render_preview_tab(dataset)


if __name__ == "__main__":
    main()
