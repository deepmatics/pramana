# How Pramana answers a question

## High Level Work Flow

```mermaid
flowchart TD
    A["1. You ask a question"] --> B["2. Your code sends Claude:<br/>question + column names and types + tool descriptions"]
    B --> C{"3. What does Claude reply?"}
    C -- "Please run this tool<br/>(stop_reason = tool_use)" --> D["4. YOUR computer runs it<br/>using session"]
    D -- "Result added to messages,<br/>Claude is called again" --> C
    C -- "Here is my answer" --> E["5. You see the answer and charts"]
```
