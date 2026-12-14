import pytest

from spreadsheet import CycleError, Spreadsheet


@pytest.fixture
def s():
    return Spreadsheet()


# ---------------- M1: store and read values ----------------
def test_m1_store_and_get(s):
    s.set("A1", 5)
    assert s.get("A1") == 5


def test_m1_overwrite(s):
    s.set("A1", 5)
    s.set("A1", 8)
    assert s.get("A1") == 8


def test_m1_empty_cell_is_zero(s):
    assert s.get("Z99") == 0


# ---------------- M2: evaluate formulas ----------------
def test_m2_references():
    assert Spreadsheet.references("=A1+B12*AA3") == {"A1", "B12", "AA3"}


def test_m2_simple_sum(s):
    s.set("A1", 2)
    s.set("B1", 3)
    s.set("C1", "=A1+B1")
    assert s.get("C1") == 5


def test_m2_precedence(s):
    s.set("A1", 2)
    s.set("B1", 3)
    s.set("C1", "=A1*B1+1")
    assert s.get("C1") == 7


def test_m2_brackets(s):
    s.set("A1", 2)
    s.set("B1", 3)
    s.set("C1", "=(A1+B1)*2")
    assert s.get("C1") == 10


def test_m2_numbers_and_division(s):
    s.set("A1", 9)
    s.set("B1", "=A1/3-1.5")
    assert s.get("B1") == pytest.approx(1.5)


def test_m2_empty_reference_is_zero(s):
    s.set("A1", "=B1+4")
    assert s.get("A1") == 4


# ---------------- M3: dependency graph ----------------
def test_m3_records_dependencies(s):
    s.set("C1", "=A1+B1")
    assert s.dependencies["C1"] == {"A1", "B1"}
    assert "C1" in s.dependents["A1"]
    assert "C1" in s.dependents["B1"]


def test_m3_overwriting_formula_drops_old_edges(s):
    s.set("C1", "=A1+B1")
    s.set("C1", "=B1")
    assert s.dependencies["C1"] == {"B1"}
    assert "C1" not in s.dependents.get("A1", set())


def test_m3_value_replaces_formula(s):
    s.set("C1", "=A1")
    s.set("C1", 7)
    assert s.dependencies.get("C1", set()) == set()
    assert "C1" not in s.dependents.get("A1", set())


# ---------------- M4: recalculation ----------------
def test_m4_direct_update(s):
    s.set("A1", 1)
    s.set("B1", "=A1*10")
    s.set("A1", 4)
    assert s.get("B1") == 40


def test_m4_chain(s):
    s.set("A1", 1)
    s.set("B1", "=A1+1")
    s.set("C1", "=B1+1")
    s.set("A1", 10)
    assert s.get("C1") == 12


def test_m4_diamond(s):
    #      A1
    #     /  \
    #   B1    C1
    #     \  /
    #      D1
    s.set("A1", 1)
    s.set("B1", "=A1+1")
    s.set("C1", "=A1*2")
    s.set("D1", "=B1+C1")
    s.set("A1", 10)
    assert s.get("D1") == 31


def test_m4_removed_dependency_stops_updating(s):
    s.set("A1", 1)
    s.set("C1", "=A1")
    s.set("C1", 7)
    s.set("A1", 100)
    assert s.get("C1") == 7


def test_m4_each_cell_recalculated_once(s, monkeypatch):
    s.set("A1", 1)
    s.set("B1", "=A1+1")
    s.set("C1", "=A1*2")
    s.set("D1", "=B1+C1")
    calls = []
    original = s.evaluate

    def counting(formula):
        calls.append(formula)
        return original(formula)

    monkeypatch.setattr(s, "evaluate", counting)
    s.set("A1", 5)
    assert sorted(calls) == sorted(["=A1+1", "=A1*2", "=B1+C1"])


# ---------------- M5: cycle detection ----------------
def test_m5_self_reference(s):
    with pytest.raises(CycleError):
        s.set("A1", "=A1+1")


def test_m5_two_cell_cycle(s):
    s.set("A1", "=B1")
    with pytest.raises(CycleError):
        s.set("B1", "=A1")


def test_m5_long_cycle(s):
    s.set("B1", "=A1")
    s.set("C1", "=B1")
    s.set("D1", "=C1")
    with pytest.raises(CycleError):
        s.set("A1", "=D1")


def test_m5_failed_set_leaves_sheet_unchanged(s):
    s.set("A1", 3)
    s.set("B1", "=A1*2")
    with pytest.raises(CycleError):
        s.set("A1", "=B1")
    assert s.get("A1") == 3
    assert s.get("B1") == 6
    assert s.dependencies.get("A1", set()) == set()
