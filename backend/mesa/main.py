import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from mesa import reports
from mesa.db import migrate
from mesa.models import Filters, OrderDetail, Report

ROOT = Path(__file__).resolve().parents[2]


def create_app(dsn: str | None = None, web_dir: Path = ROOT / "frontend" / "dist"):
    dsn = dsn or os.environ["MESA_DSN"]

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        with ConnectionPool(
            dsn, kwargs={"row_factory": dict_row}, min_size=1, max_size=4, open=False
        ) as pool:
            pool.wait(timeout=10)
            migrate(pool)
            app.state.pool = pool
            yield

    app = FastAPI(title="Mesa Clara", version="0.1.0", lifespan=lifespan)

    @app.get("/api/health")
    def health():
        with app.state.pool.connection() as conn:
            conn.execute("SELECT 1")
        return {"status": "ok"}

    @app.get("/api/report", response_model=Report)
    def report(filters: Annotated[Filters, Query()]):
        with app.state.pool.connection() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            return reports.report(conn, filters)

    @app.get("/api/orders/{order_id}", response_model=OrderDetail)
    def order(order_id: int, filters: Annotated[Filters, Query()]):
        with app.state.pool.connection() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            result = reports.detail(conn, order_id, filters)
        if result is None:
            raise HTTPException(
                status_code=404, detail="Pedido finalizado no encontrado en el rango."
            )
        return result

    @app.get(
        "/api/ranking.csv", responses={200: {"content": {"text/csv": {}}}}, response_class=Response
    )
    def export(filters: Annotated[Filters, Query()]):
        with app.state.pool.connection() as conn:
            content = reports.ranking_csv(conn, filters)
        filename = f"ranking-{filters.start}-{filters.end}.csv"
        return Response(
            content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
            },
        )

    if (web_dir / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="panel")
    return app
