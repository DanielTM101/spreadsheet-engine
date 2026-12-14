"""
Mini spreadsheet engine - starter skeleton.

Work through the milestones in order. Each has tests at the bottom of
test_spreadsheet.py. Run only the current milestone's tests with:

    pytest -k m1        (then m2, m3, ...)

Fill in every `raise NotImplementedError`. Add helper methods freely.
"""

import re


class CycleError(Exception):
    """Raised when a formula would create a circular reference."""


class Spreadsheet:
    def __init__(self):
        # Raw contents exactly as the user typed them: 5, 2.5, or "=A1+B1"
        self.raw = {}
        # Current computed value of every cell
        self.values = {}
        # M3: cell -> set of cells it READS FROM   (C1 -> {A1, B1})
        self.dependencies = {}
        # M3: cell -> set of cells that READ IT     (A1 -> {C1})
        self.dependents = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @staticmethod
    def is_formula(content):
        return isinstance(content, str) and content.startswith("=")

    def set(self, cell, content):
        self.raw[cell] = content
        if self.is_formula(content):
            self.values[cell] = self.evaluate(content)
        else:
            self.values[cell] = content


    def get(self, cell):
        return self.values.get(cell, 0)

    # ------------------------------------------------------------------
    # M2: formulas
    # ------------------------------------------------------------------
    @staticmethod
    def references(formula):
        return set(re.findall(r"[A-Z]+[0-9]+", formula))

    @staticmethod
    def tokenise(text):
        return re.findall(r"\d+\.\d+|\d+|[A-Z]+[0-9]+|[-+*/()]", text)

    def evaluate(self, formula):
        self._tokens = self.tokenise(formula[1:])   # drop the leading '='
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
            return self.get(token)              # a cell reference
        if token[0].isdigit():
            return float(token) if "." in token else int(token)
        raise ValueError(f"Unexpected token {token!r}")



    # ------------------------------------------------------------------
    # M4: recalculation
    # ------------------------------------------------------------------
    def recalculate_from(self, cell):
        """Recompute every cell downstream of `cell`, each exactly once,
        in topological order (a cell only after everything it reads from).

        Hint: first collect all downstream cells by walking `dependents`
        (BFS/DFS). Then order them with Kahn's algorithm, counting only
        edges inside that downstream set.
        """
        raise NotImplementedError

    # ------------------------------------------------------------------
    # M5: cycle detection
    # ------------------------------------------------------------------
    def would_create_cycle(self, cell, new_refs):
        """Return True if giving `cell` the dependencies `new_refs` would
        create a cycle.

        Hint: a cycle exists if, starting from any cell in new_refs and
        following `dependencies`, you can reach `cell` again. Self-reference
        (A1 = A1 + 1) is the simplest case.
        """
        raise NotImplementedError


if __name__ == "__main__":
    s = Spreadsheet()
    s.set("A1", 2)
    s.set("B1", 3)
    s.set("C1", "=(A1+B1)*2")
    print("C1 =", s.get("C1"))  # expect 10
    s.set("A1", 7)
    print("C1 =", s.get("C1"))  # expect 20 once M4 works
