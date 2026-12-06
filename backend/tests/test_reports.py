import csv
import os
from io import StringIO

import pytest
from fastapi.testclient import TestClient
from mesa.main import create_app
from mesa.reports import safe_cell

PERIOD = {"start": "2030-06-12", "end": "2030-06-13"}


@pytest.fixture
def client(tmp_path):
    dsn = os.getenv("MESA_TEST_DSN")
    if not dsn:
        pytest.fail("Define MESA_TEST_DSN con una base PostgreSQL de pruebas.")
    app = create_app(dsn, web_dir=tmp_path)
    with TestClient(app) as http:
        with app.state.pool.connection() as conn:
            conn.execute(
                """
                INSERT INTO dish VALUES (90, 'Sopa de prueba', 'Entradas'), (91, 'Torta de prueba', 'Postres');
                INSERT INTO sale_order VALUES
                    (9991, '2030-06-12 04:59:59+00', 'completed', 'room', 500000),
                    (9992, '2030-06-12 05:00:00+00', 'completed', 'room', 15000),
                    (9993, '2030-06-14 04:59:59+00', 'completed', 'delivery', 30000),
                    (9994, '2030-06-12 20:00:00+00', 'void', 'room', 900000),
                    (9995, '2030-06-14 05:00:00+00', 'completed', 'room', 600000);
                INSERT INTO sale_line VALUES
                    (9991, 1, 90, 100, 5000), (9992, 1, 90, 2, 5000), (9992, 2, 90, 1, 3000),
                    (9993, 1, 91, 1, 32000), (9994, 1, 90, 100, 9000), (9995, 1, 91, 1, 600000);
            """,
                prepare=False,
            )
        try:
            yield http
        finally:
            with app.state.pool.connection() as conn:
                conn.execute("DELETE FROM sale_line WHERE order_id BETWEEN 9991 AND 9995")
                conn.execute("DELETE FROM sale_order WHERE id BETWEEN 9991 AND 9995")
                conn.execute("DELETE FROM dish WHERE id IN (90, 91)")


def test_local_midnight_voids_and_offsetting_discrepancies(client):
    response = client.get("/api/report", params=PERIOD)
    assert response.status_code == 200
    report = response.json()
    assert report["summary"] == {
        "sales_cop": 45000,
        "orders": 2,
        "average_cop": 22500,
        "void_orders": 1,
        "lines_cop": 45000,
        "difference_cop": 0,
        "mismatches": 2,
    }
    assert report["daily"] == [
        {"day": "2030-06-12", "sales_cop": 15000},
        {"day": "2030-06-13", "sales_cop": 30000},
    ]
    assert sum(row["revenue_cop"] for row in report["ranking"]) == 45000
    assert [order["id"] for order in report["orders"]] == [9993, 9992]
    assert [row["id"] for row in report["ranking"]] == [90, 91]


def test_channel_rank_order_and_csv_use_the_same_scope(client):
    by_revenue = {**PERIOD, "sort": "revenue"}
    report = client.get("/api/report", params=by_revenue).json()
    assert [row["id"] for row in report["ranking"]] == [91, 90]
    for channel, expected in [
        ("all", [("Torta de prueba", "32000"), ("Sopa de prueba", "13000")]),
        ("room", [("Sopa de prueba", "13000")]),
    ]:
        response = client.get("/api/ranking.csv", params={**by_revenue, "channel": channel})
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/csv")
        assert "attachment" in response.headers["content-disposition"]
        rows = csv.DictReader(StringIO(response.content.decode("utf-8-sig")))
        assert [(row["Plato"], row["Ingresos COP"]) for row in rows] == expected
    room = client.get("/api/report", params={**PERIOD, "channel": "room"}).json()
    assert room["summary"]["sales_cop"] == 15000
    assert room["summary"]["difference_cop"] == 2000


def test_order_details_and_scope(client):
    response = client.get("/api/orders/9992", params=PERIOD)
    assert response.status_code == 200
    order = response.json()
    assert order["difference_cop"] == 2000
    assert sum(line["subtotal_cop"] for line in order["lines"]) == order["lines_cop"] == 13000
    for missing in (9991, 9994, 9995):
        assert client.get(f"/api/orders/{missing}", params=PERIOD).status_code == 404
    assert client.get("/api/orders/9992", params={**PERIOD, "channel": "pickup"}).status_code == 404


def test_rejects_bad_ranges_and_returns_zero_for_empty_day(client):
    for params in (
        {"start": "2030-06-14", "end": "2030-06-13"},
        {"start": "2030-01-01", "end": "2030-06-13"},
        {**PERIOD, "channel": "cualquier-canal"},
    ):
        assert client.get("/api/report", params=params).status_code == 422
    report = client.get("/api/report", params={**PERIOD, "channel": "pickup"}).json()
    assert report["summary"] == dict.fromkeys(report["summary"], 0)
    assert not report["orders"] and not report["ranking"]
    assert len(report["daily"]) == 2
    assert all(row["sales_cop"] == 0 for row in report["daily"])


@pytest.mark.parametrize("value", ["=SUM(A1)", "  +1", "-3", "@A1", "\ttexto"])
def test_csv_formula_prefixes_are_exported_as_text(value):
    assert safe_cell(value) == "'" + value
    assert safe_cell("Arroz con pollo") == "Arroz con pollo"
