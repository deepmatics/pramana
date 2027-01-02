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
