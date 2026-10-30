# Mermaid Flowcharts in Markdown: Quick Guide

> **Origin:** Written by Claude (Claude Code, model Claude Opus 5.5) on 2026-10-30 at my request, as a syntax reference for the diagram in `docs/design.md`.

## 1. Basic block

Put the diagram in a fenced code block tagged `mermaid`. GitHub renders it as a diagram. VS Code's built-in Markdown preview shows only the code unless a Mermaid preview extension is installed.

````markdown
```mermaid
flowchart LR
    A[Start] --> B[Finish]
```
````

## 2. Direction (first line)

| Keyword | Direction |
|---|---|
| `flowchart TD` (or `TB`) | Top to bottom |
| `flowchart LR` | Left to right |
| `flowchart BT` / `RL` | Bottom to top / right to left |

## 3. Node shapes

An id comes first, then the label inside the brackets. Ids must be one word and should be unique. The label is what's shown.

| Syntax | Shape | Typical use |
|---|---|---|
| `A[Text]` | Rectangle | Component, step |
| `A(Text)` | Rounded rectangle | Process, service |
| `A([Text])` | Stadium (pill) | Start / end |
| `A{Text}` | Diamond | Decision |
| `A[(Text)]` | Cylinder | Database |
| `A((Text))` | Circle | State, event |
| `A[/Text/]` | Parallelogram | Input / output |

Define a node's label once; after that, refer to it by id alone.

## 4. Links (arrows)

| Syntax | Meaning |
|---|---|
| `A --> B` | Arrow |
| `A --- B` | Line, no arrowhead |
| `A -.-> B` | Dotted arrow (optional, async) |
| `A ==> B` | Thick arrow (main path) |
| `A -->\|label\| B` or `A -- label --> B` | Arrow with text |
| `A --> B & C` | One source to several targets |
| `A --> B --> C` | Chain |

## 5. Subgraphs (grouping)

```mermaid
flowchart LR
    Client([Client]) --> API
    subgraph Server["Server"]
        API[HTTP layer] --> Logic(Business rules) --> Data[(Database)]
    end
```

- `subgraph id["Title"]` ... `end`.
- You can link to or from a subgraph id.
- `direction LR` on the first line inside a subgraph changes that group's own direction.

## 6. Decisions

```mermaid
flowchart TD
    Req([Request]) --> Check{Valid?}
    Check -->|yes| Save[Apply change]
    Check -->|no| Reject[Return error]
```

## 7. Comments and styling (optional)

```text
%% This is a comment; Mermaid ignores it
classDef warn fill:#fde,stroke:#c33
Reject:::warn
```

Keep styling minimal. The grader checks that the diagram matches the code, not how it looks.

## 8. Common pitfalls

| Problem | Fix |
|---|---|
| Label has `( ) [ ] { } : ;` or `/` and breaks parsing | Quote it: `A["GET /orders/{id}"]` |
| Node id `end` (lowercase) breaks the diagram | Rename (`End`, `done`) or quote the label |
| An id starting with `o` or `x` right after `---` / `-->` turns into a circle/cross arrowhead (`A---oB`) | Put a space before the id: `A --- oB` |
| Same id used for two different things | Ids are global within a diagram; make each one unique |
| Diagram doesn't render | Check the fence is exactly ` ```mermaid ` and the first line is `flowchart <dir>` |
| Line breaks in a label | Use `<br>` inside a quoted label: `A["Line 1<br>Line 2"]` |

## 9. Other diagram types allowed by the PDF

The PDF accepts a **component or sequence** diagram. A flowchart (shown above) works for component diagrams. A sequence diagram looks like this:

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    participant D as Database
    C->>S: request
    S->>D: query
    D-->>S: rows
    S-->>C: response
```

- `->>` is a call and `-->>` is a reply.
- `alt` / `else` / `end` shows branches.
- `Note over S: text` adds a note.

## 10. Checking a diagram

- Preview it in GitHub, or in VS Code with a Mermaid preview extension.
- Or paste it into the Mermaid Live Editor (`mermaid.live`). Diagrams contain no secrets, but paste only the diagram, nothing else.
- Before submitting, compare every box and arrow against the real code (file names, endpoints, tables). A diagram that doesn't match the code costs spec and design marks.
