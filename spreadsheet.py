"""
Mini spreadsheet engine - starter skeleton.

Work through the milestones in order. Each has tests at the bottom of
test_spreadsheet.py. Run only the current milestone's tests with:

    pytest -k m1        (then m2, m3, ...)

Fill in every `raise NotImplementedError`. Add helper methods freely.
"""

import re

from collections import deque


class CycleError(Exception):
    """Raised when a formula would create a circular reference."""


class Spreadsheet:
    def __init__(self):
        self.raw = {}           # what the user typed
        self.values = {}        # computed results
        self.dependencies = {}  # cell -> cells it reads from
        self.dependents = {}    # cell -> cells that read it

    @staticmethod
    def is_formula(content):
        return isinstance(content, str) and content.startswith("=")

    def set(self, cell, content):
        refs = self.references(content) if self.is_formula(content) else set()
        if refs and self.would_create_cycle(cell, refs):          # M5: check first
            raise CycleError(f"{cell} would create a circular reference")
        self._set_dependencies(cell, refs)                        # M3: rewire
        self.raw[cell] = content                                  # M1/M2: store
        self.values[cell] = self.evaluate(content) if self.is_formula(content) else content
        self.recalculate_from(cell)                               # M4: propagate

    def get(self, cell):
        return self.values.get(cell, 0)

    # ---------- M2: parsing ----------
    @staticmethod
    def references(formula):
        return set(re.findall(r"[A-Z]+[0-9]+", formula))

    @staticmethod
    def tokenise(text):
        return re.findall(r"\d+\.\d+|\d+|[A-Z]+[0-9]+|[-+*/()]", text)

    def evaluate(self, formula):
        self._tokens = self.tokenise(formula[1:])
        self._pos = 0
        result = self._expr()
        if self._pos != len(self._tokens):
            raise ValueError(f"Unexpected token {self._tokens[self._pos]!r}")
        return result

    def _peek(self):
        return self._tokens[self._pos] if self._pos < len(self._tokens) else None

    def _next(self):
        if self._pos >= len(self._tokens):
            raise ValueError("Formula ended unexpectedly")
        token = self._tokens[self._pos]
        self._pos += 1
        return token

    def _expr(self):
        value = self._term()
        while self._peek() in ("+", "-"):
            op = self._next()
            right = self._term()
            value = value + right if op == "+" else value - right
        return value

    def _term(self):
        value = self._factor()
        while self._peek() in ("*", "/"):
            op = self._next()
            right = self._factor()
            value = value * right if op == "*" else value / right
        return value

    def _factor(self):
        token = self._next()
        if token == "(":
            value = self._expr()
            if self._next() != ")":
                raise ValueError("Missing closing bracket")
            return value
        if token[0].isalpha():
            return self.get(token)
        if token[0].isdigit():
            return float(token) if "." in token else int(token)
        raise ValueError(f"Unexpected token {token!r}")

    # ---------- M3: graph ----------
    def _set_dependencies(self, cell, refs):
        for old in self.dependencies.get(cell, set()):
            self.dependents[old].discard(cell)
        self.dependencies[cell] = refs
        for ref in refs:
            self.dependents.setdefault(ref, set()).add(cell)

    # ---------- M4: recalculation ----------
    def recalculate_from(self, cell):
        downstream = set()
        queue = deque([cell])
        while queue:
            current = queue.popleft()
            for dep in self.dependents.get(current, set()):
                if dep not in downstream:
                    downstream.add(dep)
                    queue.append(dep)
        in_degree = {c: len(self.dependencies[c] & downstream) for c in downstream}
        ready = deque(c for c in downstream if in_degree[c] == 0)
        while ready:
            current = ready.popleft()
            self.values[current] = self.evaluate(self.raw[current])
            for dep in self.dependents.get(current, set()):
                if dep in downstream:
                    in_degree[dep] -= 1
                    if in_degree[dep] == 0:
                        ready.append(dep)

    # ---------- M5: cycles ----------
    def would_create_cycle(self, cell, new_refs):
        stack = list(new_refs)
        seen = set()
        while stack:
            current = stack.pop()
            if current == cell:
                return True
            if current in seen:
                continue
            seen.add(current)
            stack.extend(self.dependencies.get(current, set()))
        return False



if __name__ == "__main__":
    s = Spreadsheet()
    s.set("A1", 2)
    s.set("B1", 3)
    s.set("C1", "=(A1+B1)*2")
    print("C1 =", s.get("C1"))  # expect 10
    s.set("A1", 7)
    print("C1 =", s.get("C1"))  # expect 20 once M4 works
