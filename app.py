"""
Web front end for the spreadsheet engine.

The engine (spreadsheet.py) knows nothing about HTTP or browsers. This file
wraps it in a small REST API, and static/index.html is the browser grid that
calls that API.

Run:
    pip install fastapi uvicorn
    uvicorn app:app --reload
then open http://127.0.0.1:8000
"""

import copy
import re
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from spreadsheet import CycleError, Spreadsheet

CELL_NAME = re.compile(r"^[A-Z]+[0-9]+$")
STATIC = Path(__file__).parent / "static"


class RecordingDict(dict):
    """A dict that remembers the order keys are written in.

    Swapped in for the engine's `values` so the API can report the order in
    which cells were recalculated, without changing the engine itself.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.writes = []

    def __setitem__(self, key, value):
        self.writes.append(key)
        super().__setitem__(key, value)


class Workbook:
    """Holds one sheet plus the bits only a UI cares about."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.sheet = Spreadsheet()
        self.sheet.values = RecordingDict()
        self.cleared = set()  # cells the user emptied (shown blank, value 0)

    def set(self, cell, content):
        """Apply one edit. On any error, roll back so the sheet is unchanged."""
        snapshot = copy.deepcopy((self.sheet, self.cleared))
        self.sheet.values.writes = []
        try:
            if content == "":
                if cell not in self.sheet.raw:
                    return []
                self.sheet.set(cell, 0)
                self.cleared.add(cell)
            else:
                self.sheet.set(cell, content)
                self.cleared.discard(cell)
        except Exception:
            self.sheet, self.cleared = snapshot
            raise
        order = []
        for name in self.sheet.values.writes:
            if name not in order:
                order.append(name)
        return order

    def to_json(self):
        cells = {}
        for name, raw in self.sheet.raw.items():
            if name in self.cleared:
                continue
            cells[name] = {
                "raw": raw if isinstance(raw, str) else str(raw),
                "value": self.sheet.get(name),
                "reads": sorted(self.sheet.dependencies.get(name, set())),
                "usedBy": sorted(
                    c for c in self.sheet.dependents.get(name, set()) if c not in self.cleared
                ),
            }
        return {"cells": cells}


def parse_content(text):
    """Turn what the user typed into a number, a formula, or '' (clear)."""
    text = text.strip()
    if text == "":
        return ""
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    if text.startswith("="):
        return "=" + text[1:].replace(" ", "").upper()
    raise HTTPException(400, "Enter a number, or a formula starting with = such as =A1+B1.")


app = FastAPI(title="Spreadsheet engine")
book = Workbook()


class Edit(BaseModel):
    content: str


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/sheet")
def get_sheet():
    return book.to_json()


@app.put("/api/cells/{name}")
def put_cell(name: str, edit: Edit):
    name = name.upper()
    if not CELL_NAME.match(name):
        raise HTTPException(400, f"{name} isn't a cell name. Use a column and a row, like B4.")
    content = parse_content(edit.content)
    try:
        order = book.set(name, content)
    except CycleError:
        raise HTTPException(409, f"That formula would make {name} depend on itself, which is a circular reference. The sheet is unchanged.")
    except ZeroDivisionError:
        raise HTTPException(400, f"The formula in {name} divides by zero.")
    except ValueError as err:
        raise HTTPException(400, f"The formula in {name} can't be read: {err}.")
    return {**book.to_json(), "recalculated": order}


@app.post("/api/reset")
def reset():
    book.reset()
    return book.to_json()


@app.post("/api/example")
def example():
    """Load a small diamond-shaped example that shows ordered recalculation."""
    book.reset()
    for cell, content in [
        ("A1", 1),
        ("B1", "=A1+1"),
        ("C1", "=A1*2"),
        ("D1", "=B1+C1"),
        ("A3", 1000),
        ("B3", 0.05),
        ("C3", "=A3*B3"),
        ("D3", "=A3+C3"),
    ]:
        book.set(cell, content)
    return book.to_json()
