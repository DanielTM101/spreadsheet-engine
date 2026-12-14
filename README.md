# Spreadsheet Engine

A small spreadsheet calculation engine. Cells hold numbers or formulas (`=(A1+B1)*2`), and when a cell changes, every dependent cell is recalculated in the correct order. Circular references are rejected.

Implemented in Python, with C++ and C# versions planned to compare the same design across languages.

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest                          # engine and API tests
uvicorn app:app --reload        # then open http://127.0.0.1:8000
```

## Web interface

![The web interface after changing A1 to 10](screenshot.png)

A browser grid sits on top of the engine. Edit any cell and its dependants recalculate in order, each one briefly highlighted in the sequence it was updated. Select a cell to see the cells it reads from (blue) and the cells that use it (amber), and the panel lists the exact recalculation order. Circular references and bad formulas are rejected with a message, and the sheet is left unchanged.

The project is split into three layers, each unaware of the one above it:

```text
static/index.html   browser grid (HTML, CSS, JavaScript)
        |  JSON over HTTP
app.py              REST API (FastAPI): validation, rollback on error, recalculation order
        |  Python calls
spreadsheet.py      the engine: parsing, dependency graph, recalculation, cycle detection
```

| Endpoint | Purpose |
| --- | --- |
| `GET /api/sheet` | All cells with contents, values and dependencies |
| `PUT /api/cells/{cell}` | Set a number or formula; returns the recalculation order |
| `POST /api/example` | Load a small example sheet |
| `POST /api/reset` | Clear the sheet |

```python
from spreadsheet import Spreadsheet

s = Spreadsheet()
s.set("A1", 2)
s.set("B1", 3)
s.set("C1", "=(A1+B1)*2")
print(s.get("C1"))   # 10
s.set("A1", 7)
print(s.get("C1"))   # 20, recalculated automatically
```

## Design

**Parsing.** Formulas are split into tokens (numbers, cell names, operators, brackets) and evaluated by a recursive-descent parser. Operator precedence comes from the grammar itself:

```text
expr   := term   (('+' | '-') term)*
term   := factor (('*' | '/') factor)*
factor := NUMBER | CELL | '(' expr ')'
```

`eval()` is deliberately not used.

**Dependency graph.** Two maps: `dependencies` (what a cell reads from) and `dependents` (which cells read from it). Overwriting a formula removes its old edges.

**Recalculation.** When a cell changes, a BFS collects every downstream cell, and Kahn's algorithm orders them so each cell is recomputed exactly once, after all its inputs. This handles "diamond" dependencies correctly.

**Cycle detection.** Before a formula is accepted, a DFS checks whether the new references can reach the cell being set. Invalid edits are rejected before any state changes, so the sheet is never left half-updated.

## Complexity

| Operation | Cost |
| --- | --- |
| Set a cell | O(L + k): formula length plus number of references |
| Recalculate after a change | O(V + E) over the affected subgraph only |
| Cycle check | O(V + E) over cells reachable from the new references |
| Read a cell | O(1) |

## Limitations and next steps

- No unary minus, functions (`SUM`, `AVERAGE`) or ranges (`A1:A10`) yet
- Errors raise exceptions rather than producing Excel-style error values (`#DIV/0!`); the API rolls back failed edits, but the engine itself does not yet
- One shared in-memory sheet; no saving or multiple users
- Formulas are re-tokenised on every recalculation; caching parsed formulas is a planned optimisation
- Planned: performance comparison of the Python, C++ and C# versions on 10,000 chained cells
