from typing import Any

from sqlalchemy import ColumnElement, Row, case, func, literal, or_, select
from sqlalchemy.orm import Session

from app.models import Employee
from app.schemas.analytics import Dimension, PayFigures, PayStats, SalaryBand
from app.schemas.employee import EmployeeFilters
from app.services.employees import apply_filters

BAND_WIDTH_USD = 25_000
TOP_BAND = 8  # $200k and above

EVERYONE = "Everyone"


def summarise(db: Session, filters: EmployeeFilters) -> PayStats:
    groups = _pay_stats(db, filters, literal(EVERYONE))
    return groups[0] if groups else PayStats(name=EVERYONE, headcount=0)


def break_down(db: Session, filters: EmployeeFilters, dimension: Dimension) -> list[PayStats]:
    """One entry per country, department or job title, highest median first."""
    return _pay_stats(db, filters, getattr(Employee, dimension))


def salary_bands(db: Session, filters: EmployeeFilters) -> list[SalaryBand]:
    band = case(
        (Employee.salary_usd >= TOP_BAND * BAND_WIDTH_USD, TOP_BAND),
        else_=Employee.salary_usd // BAND_WIDTH_USD,
    )
    rows = db.execute(apply_filters(select(band, func.count()), filters).group_by(band)).all()
    counts = {number: headcount for number, headcount in rows}
    return [
        SalaryBand(
            label=_band_label(number),
            minimum_usd=number * BAND_WIDTH_USD,
            headcount=counts.get(number, 0),
        )
        for number in range(TOP_BAND + 1)
    ]


def _band_label(number: int) -> str:
    start, end = number * BAND_WIDTH_USD // 1000, (number + 1) * BAND_WIDTH_USD // 1000
    if number == 0:
        return f"Under ${end}k"
    if number == TOP_BAND:
        return f"${start}k+"
    return f"${start}k-{end}k"


def _pay_stats(db: Session, filters: EmployeeFilters, group: ColumnElement[str]) -> list[PayStats]:
    # SQLite has no MEDIAN. Number the salaries inside each group, then average the middle one
    # (odd count) or the middle two (even count).
    ranked = apply_filters(
        select(
            group.label("name"),
            Employee.currency,
            Employee.salary,
            Employee.salary_usd,
            func.row_number()
            .over(partition_by=group, order_by=(Employee.salary_usd, Employee.salary))
            .label("position"),
            func.count().over(partition_by=group).label("size"),
        ),
        filters,
    ).subquery()
    is_middle = or_(
        ranked.c.position == (ranked.c.size + 1) // 2,
        ranked.c.position == (ranked.c.size + 2) // 2,
    )
    rows = db.execute(
        select(
            ranked.c.name,
            func.count().label("headcount"),
            func.min(ranked.c.currency).label("currency"),
            func.count(ranked.c.currency.distinct()).label("currencies"),
            *_figure_columns(ranked.c.salary_usd, is_middle, "usd"),
            *_figure_columns(ranked.c.salary, is_middle, "local"),
        )
        .group_by(ranked.c.name)
        .order_by(func.avg(case((is_middle, ranked.c.salary_usd))).desc(), ranked.c.name)
    )
    return [_to_pay_stats(row) for row in rows]


def _figure_columns(
    salary: ColumnElement[int], is_middle: ColumnElement[bool], prefix: str
) -> list[ColumnElement[Any]]:
    return [
        func.avg(case((is_middle, salary))).label(f"{prefix}_median"),
        func.avg(salary).label(f"{prefix}_average"),
        func.min(salary).label(f"{prefix}_minimum"),
        func.max(salary).label(f"{prefix}_maximum"),
        func.sum(salary).label(f"{prefix}_total"),
    ]


def _to_pay_stats(row: Row[Any]) -> PayStats:
    one_currency = row.currencies == 1
    return PayStats(
        name=row.name,
        headcount=row.headcount,
        usd=_to_figures(row, "usd"),
        currency=row.currency if one_currency else None,
        local=_to_figures(row, "local") if one_currency else None,
    )


def _to_figures(row: Row[Any], prefix: str) -> PayFigures:
    return PayFigures(
        **{name: round(getattr(row, f"{prefix}_{name}")) for name in PayFigures.model_fields}
    )
