import csv
from io import StringIO

from mesa.models import Filters

# Dates use a half-open interval in the restaurant's business time zone.
SCOPE = """
WITH selected AS (
    SELECT * FROM sale_order
    WHERE placed_at >= (%(start)s::date::timestamp AT TIME ZONE 'America/Bogota')
      AND placed_at < ((%(end)s::date + 1)::timestamp AT TIME ZONE 'America/Bogota')
      AND (%(channel)s = 'all' OR channel = %(channel)s)
), completed AS (
    SELECT * FROM selected WHERE status = 'completed'
)
"""

RECONCILED = """
, reconciled AS (
    SELECT o.id, o.placed_at, o.channel, o.declared_cop,
           coalesce(sum(l.quantity::bigint * l.unit_cop), 0) AS lines_cop,
           o.declared_cop - coalesce(sum(l.quantity::bigint * l.unit_cop), 0) AS difference_cop
    FROM completed o LEFT JOIN sale_line l ON l.order_id = o.id
    GROUP BY o.id, o.placed_at, o.channel, o.declared_cop
)
"""

RANKING = (
    SCOPE
    + """
SELECT d.id, d.name, d.category, sum(l.quantity) AS units,
       sum(l.quantity::bigint * l.unit_cop) AS revenue_cop
FROM completed o JOIN sale_line l ON l.order_id = o.id JOIN dish d ON d.id = l.dish_id
GROUP BY d.id
ORDER BY CASE WHEN %(sort)s = 'units' THEN sum(l.quantity)
              ELSE sum(l.quantity::bigint * l.unit_cop) END DESC, d.name, d.id
"""
)

SUMMARY = (
    SCOPE
    + RECONCILED
    + """
SELECT coalesce(sum(declared_cop), 0) AS sales_cop, count(*) AS orders,
       coalesce(round(avg(declared_cop)), 0) AS average_cop,
       (SELECT count(*) FROM selected WHERE status = 'void') AS void_orders,
       coalesce(sum(lines_cop), 0) AS lines_cop,
       coalesce(sum(difference_cop), 0) AS difference_cop,
       count(*) FILTER (WHERE difference_cop <> 0) AS mismatches
FROM reconciled
"""
)

DAILY = (
    SCOPE
    + """
, totals AS (
    SELECT (placed_at AT TIME ZONE 'America/Bogota')::date AS day, sum(declared_cop) AS sales_cop
    FROM completed GROUP BY 1
)
SELECT %(start)s::date + days.offset_day AS day, coalesce(totals.sales_cop, 0) AS sales_cop
FROM generate_series(0, %(end)s::date - %(start)s::date) AS days(offset_day)
LEFT JOIN totals ON totals.day = %(start)s::date + days.offset_day
ORDER BY 1
"""
)

ORDERS = (
    SCOPE
    + RECONCILED
    + """
SELECT * FROM reconciled
ORDER BY (difference_cop <> 0) DESC, placed_at DESC, id DESC LIMIT 50
"""
)


def report(conn, filters: Filters):
    params = filters.model_dump()
    return {
        "filters": filters,
        "summary": conn.execute(SUMMARY, params).fetchone(),
        "daily": conn.execute(DAILY, params).fetchall(),
        "ranking": conn.execute(RANKING, params).fetchall(),
        "orders": conn.execute(ORDERS, params).fetchall(),
    }


def detail(conn, order_id: int, filters: Filters):
    params = {**filters.model_dump(), "id": order_id}
    order = conn.execute(
        SCOPE + RECONCILED + "SELECT * FROM reconciled WHERE id = %(id)s", params
    ).fetchone()
    if order is None:
        return None
    lines = conn.execute(
        """
        SELECT l.line_number, d.name, l.quantity, l.unit_cop,
               l.quantity::bigint * l.unit_cop AS subtotal_cop
        FROM sale_line l JOIN dish d ON d.id = l.dish_id
        WHERE l.order_id = %s ORDER BY l.line_number
        """,
        (order_id,),
    ).fetchall()
    return {**order, "lines": lines}


def safe_cell(value: str) -> str:
    # Preserve names as text in spreadsheets that interpret formulas automatically.
    return (
        "'" + value
        if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))
        else value
    )


def ranking_csv(conn, filters: Filters) -> str:
    rows = conn.execute(RANKING, filters.model_dump()).fetchall()
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(("Plato", "Categoría", "Unidades", "Ingresos COP"))
    for row in rows:
        writer.writerow(
            (safe_cell(row["name"]), safe_cell(row["category"]), row["units"], row["revenue_cop"])
        )
    return "\ufeff" + stream.getvalue()
