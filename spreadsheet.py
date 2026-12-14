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
    def set(self, cell, content):
        """Store a number or a formula string starting with '=' in `cell`.

        M1: just store numbers.
        M2: if content is a formula, evaluate it.
        M3: record which cells the formula depends on (and forget old ones).
        M4: after changing a cell, recalculate everything downstream of it.
        M5: before accepting a formula, reject it if it creates a cycle,
            leaving the sheet exactly as it was.
        """
        raise NotImplementedError

    def get(self, cell):
        """Return the computed value of `cell`. Empty cells count as 0."""
        raise NotImplementedError

    # ------------------------------------------------------------------
    # M2: formulas
    # ------------------------------------------------------------------
    @staticmethod
    def references(formula):
        """Return the set of cell names used in a formula.

        Hint: a regular expression like r"[A-Z]+[0-9]+" finds A1, B12, AA3.
        """
        raise NotImplementedError

    def evaluate(self, formula):
        """Compute a formula like "=(A1+B1)*2" using current cell values.

        Suggested path:
          1. Tokenise: numbers, cell names, + - * / ( ).
          2. Start simple: support only + between cells and numbers.
          3. Then add * / and brackets with a recursive-descent parser:
               expr   := term (('+'|'-') term)*
               term   := factor (('*'|'/') factor)*
               factor := NUMBER | CELL | '(' expr ')'
        Do NOT use Python's eval() - interviewers will ask why (security,
        and it skips the parsing problem they want to see you solve).
        """
        raise NotImplementedError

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
