# How Pramana answers a question

## The big picture

```mermaid
flowchart TD
    A["1. You ask a question"] --> B["2. Your code sends Claude:<br/>question + column names and types + tool descriptions"]
    B --> C{"3. What does Claude reply?"}
    C -- "Please run this tool<br/>(stop_reason = tool_use)" --> D["4. YOUR computer runs it<br/>using session"]
    D -- "Result added to messages,<br/>Claude is called again" --> C
    C -- "Here is my answer" --> E["5. You see the answer and charts"]
```

**Claude only writes text and requests. Your computer does all the running.**

## Step by step, following one question

Question used here: *"Show average monthly income by department, with a chart."*
The values and SQL are examples. Claude may write them differently each time.

```mermaid
sequenceDiagram
    box Your computer
        participant U as app.py / cli.py
        participant D as dataset.py + profiler.py
        participant A as agent.py
        participant S as session (tools.py)
    end
    box Anthropic servers
        participant C as Claude
    end

    Note over U,D: STEP 1 - Load the data and learn its shape
    U->>D: Dataset.from_csv(path)
    Note over D: DuckDB runs SUMMARIZE<br/>result is saved in dataset.profile
    D-->>U: dataset = table (df) + profile

    Note over U,A: STEP 2 - Ask
    U->>A: ask_agent(dataset, question)

    Note over A,S: STEP 3 - Prepare. Nothing is sent to Claude yet
    A->>S: session = AnalysisSession(dataset.df)
    Note over S: df = your data<br/>last_result = None<br/>charts = []
    Note over A: column_metadata = "department (VARCHAR),<br/>monthly_income (BIGINT), ..."
    Note over A: system_prompt = role + column_metadata + rules
    Note over A: messages = [ your question ]

    Note over A,C: STEP 4 - First call. This is how Claude learns the columns
    A->>C: system_prompt + TOOL_DEFINITIONS + messages
    Note over C: CLAUDE WRITES THE SQL HERE
    C-->>A: response: tool_use, name = run_sql_query,<br/>input = {"sql": "SELECT department,<br/>AVG(monthly_income) AS avg_income<br/>FROM tbl GROUP BY department"}
    Note over A: messages.append(Claude's request)

    Note over A,S: STEP 5 - Your computer runs the SQL
    A->>S: _run_tools calls<br/>session.run_tool(block.name, block.input)
    Note over S: run_sql_query(sql)<br/>1. block file access<br/>2. allow only one SELECT<br/>3. DuckDB runs it on df<br/>4. last_result = result table
    S-->>A: (rows as text, is_error = False)
    Note over A: messages.append(tool_result)

    Note over A,C: STEP 6 - Second call, now including the rows
    A->>C: system_prompt + TOOL_DEFINITIONS + messages
    C-->>A: response: tool_use, name = create_chart,<br/>input = {"chart_type": "bar", "x": "department",<br/>"y": "avg_income", "title": "..."}
    Note over A: messages.append(Claude's request)

    Note over A,S: STEP 7 - Your computer draws the chart
    A->>S: session.run_tool(block.name, block.input)
    Note over S: create_chart(...)<br/>gets the numbers from last_result<br/>adds the figure to charts
    S-->>A: ("Success: Created bar chart...", False)
    Note over A: messages.append(tool_result)

    Note over A,C: STEP 8 - Third call
    A->>C: system_prompt + TOOL_DEFINITIONS + messages
    C-->>A: response: the answer in words<br/>(stop_reason is not tool_use)

    Note over U,S: STEP 9 - Hand everything back
    A-->>U: return answer, session.charts
    Note over U: shows the text and the charts
```

## What `messages` and `session` hold at each step

| After step | `messages` (sent to Claude) | `session` (stays on your computer) |
|---|---|---|
| 3 | question | data |
| 4 | question, SQL request | data |
| 5 | question, SQL request, rows | data, `last_result` |
| 6 | question, SQL request, rows, chart request | data, `last_result` |
| 7 | question, SQL request, rows, chart request, "Success" | data, `last_result`, 1 chart |
| 8 | all of the above, then the answer | data, `last_result`, 1 chart |

## Questions and answers

### What does `session = AnalysisSession(dataset.df)` do?

It creates the object that runs Claude's tools and remembers what they produced (step 3).

### Why don't I see `session` in `response` or `messages.append`?

`session` is never sent to Claude. It is used inside this one line:

```python
messages.append({"role": "user", "content": _run_tools(session, response)})
```

which means:

```python
tool_results = _run_tools(session, response)                  # session runs the tool
messages.append({"role": "user", "content": tool_results})    # only the text result is added
```

### Where does Claude produce the SQL?

On Anthropic's servers, during `client.messages.create(...)` (step 4). No line of your code writes
it. It arrives in `response.content` as `block.input["sql"]`.

### How does it get from Claude's reply to DuckDB?

```text
agent.py   session.run_tool(block.name, block.input)
tools.py   tools[name](**arguments)        ->  run_sql_query(sql="SELECT ...")
tools.py   con.execute(sql).df()           ->  DuckDB runs it
```

`**arguments` turns `{"sql": "..."}` into `sql="..."`.

### How does Claude know the columns?

Your code tells it, in `_build_system_prompt` (`agent.py`):

```python
column_metadata = ", ".join(f'{c["name"]} ({c["dtype"]})' for c in dataset.profile["columns"])
```

`TOOL_DEFINITIONS` (`tools.py`) tells it which tools exist and what each one needs.

### What leaves my computer?

| Sent to Claude | Stays on your computer |
|---|---|
| Your question | The CSV file and the full table |
| Dataset name, column names and types | The full profile |
| Tool descriptions and rules | `session` |
| Query results (up to 50 rows per query) | The chart objects |

## Things that can happen along the way

- **A tool fails** (for example, a wrong column name): the error text goes into `messages`, and
  Claude can try again.
- **Claude keeps asking for tools:** the loop stops after `MAX_TURNS` calls (`config.py`).
- **The web app:** `app.py` does step 1 when the page opens, not when you ask.
