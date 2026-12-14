import pytest
from fastapi.testclient import TestClient

import app as web


@pytest.fixture
def client():
    web.book.reset()
    return TestClient(web.app)


def put(client, cell, content):
    return client.put(f"/api/cells/{cell}", json={"content": content})


def test_api_set_and_read(client):
    put(client, "A1", "2")
    put(client, "B1", "3")
    res = put(client, "C1", "=(A1+B1)*2")
    assert res.status_code == 200
    assert res.json()["cells"]["C1"]["value"] == 10
    assert res.json()["cells"]["C1"]["reads"] == ["A1", "B1"]


def test_api_reports_recalculation_order(client):
    client.post("/api/example")
    res = put(client, "A1", "10")
    order = res.json()["recalculated"]
    assert order[0] == "A1"
    assert order[-1] == "D1"                     # D1 waits for B1 and C1
    assert sorted(order[1:3]) == ["B1", "C1"]
    assert res.json()["cells"]["D1"]["value"] == 31


def test_api_rejects_cycle_and_leaves_sheet_unchanged(client):
    put(client, "A1", "3")
    put(client, "B1", "=A1*2")
    res = put(client, "A1", "=B1")
    assert res.status_code == 409
    cells = client.get("/api/sheet").json()["cells"]
    assert cells["A1"]["value"] == 3
    assert cells["B1"]["value"] == 6


def test_api_divide_by_zero_rolls_back(client):
    put(client, "A1", "5")
    res = put(client, "B2", "=A1/0")
    assert res.status_code == 400
    assert "B2" not in client.get("/api/sheet").json()["cells"]


def test_api_rejects_text(client):
    assert put(client, "A1", "hello").status_code == 400


def test_api_clear_cell(client):
    put(client, "A1", "5")
    put(client, "B1", "=A1+1")
    res = put(client, "A1", "")
    cells = res.json()["cells"]
    assert "A1" not in cells
    assert cells["B1"]["value"] == 1
