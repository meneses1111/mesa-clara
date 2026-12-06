from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, model_validator

Channel = Literal["all", "room", "delivery", "pickup"]
Ranking = Literal["units", "revenue"]


class Filters(BaseModel):
    start: date = date(2026, 11, 24)
    end: date = date(2026, 11, 30)
    channel: Channel = "all"
    sort: Ranking = "units"

    @model_validator(mode="after")
    def check_dates(self):
        if self.start > self.end or self.end - self.start > timedelta(days=91):
            raise ValueError("Selecciona un rango válido de hasta 92 días.")
        if self.start.year < 2000 or self.end.year > 2100:
            raise ValueError("Selecciona fechas entre 2000 y 2100.")
        return self


class Summary(BaseModel):
    sales_cop: int
    orders: int
    average_cop: int
    void_orders: int
    lines_cop: int
    difference_cop: int
    mismatches: int


class DailySales(BaseModel):
    day: date
    sales_cop: int


class DishRanking(BaseModel):
    id: int
    name: str
    category: str
    units: int
    revenue_cop: int


class Order(BaseModel):
    id: int
    placed_at: datetime
    channel: Literal["room", "delivery", "pickup"]
    declared_cop: int
    lines_cop: int
    difference_cop: int


class Line(BaseModel):
    line_number: int
    name: str
    quantity: int
    unit_cop: int
    subtotal_cop: int


class OrderDetail(Order):
    lines: list[Line]


class Report(BaseModel):
    filters: Filters
    summary: Summary
    daily: list[DailySales]
    ranking: list[DishRanking]
    orders: list[Order]
