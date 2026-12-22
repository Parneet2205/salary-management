"""Answer a pay question: read it into a plan, run the plan, describe the result."""

from sqlalchemy.orm import Session

from app.schemas.analytics import PayStats
from app.schemas.ask import AnswerTable, AskResponse, Measure, QueryPlan
from app.schemas.employee import EmployeeFilters, EmployeeQuery
from app.services import analytics, question_llm
from app.services.employees import list_employees
from app.services.question_parser import (
    DEFAULT_EARNERS,
    QuestionNotUnderstoodError,
    parse_question,
)

EXAMPLE_QUESTIONS = [
    "What is the median salary in Germany?",
    "Which country has the highest average salary?",
    "Top 5 earners in Engineering",
    "Compare India and the United States",
    "How many people earn over $150k?",
    "Total payroll by department",
    "Salary bands in the UK",
]

MEASURE_LABELS: dict[Measure, str] = {
    "median": "Median salary",
    "average": "Average salary",
    "minimum": "Lowest salary",
    "maximum": "Highest salary",
    "total": "Total payroll",
    "headcount": "Headcount",
}
DIMENSION_LABELS = {"country": "Country", "department": "Department", "job_title": "Job title"}

Answer = tuple[str, AnswerTable | None]


def ask(db: Session, question: str) -> AskResponse:
    read_by = "rules"
    try:
        plan = parse_question(question)
    except QuestionNotUnderstoodError as reason:
        plan = question_llm.read_question(question)
        if plan is None:
            return AskResponse(understood=False, answer=str(reason))
        read_by = "llm"

    if plan.intent == "earners":
        answer, table = _list_earners(db, plan)
    elif plan.intent == "bands":
        answer, table = _show_bands(db, plan)
    elif plan.group_by:
        answer, table = _compare_groups(db, plan)
    else:
        answer, table = _summarise(db, plan)
    return AskResponse(
        understood=True, answer=answer, read_as=_describe(plan), read_by=read_by, table=table
    )


def _summarise(db: Session, plan: QueryPlan) -> Answer:
    stats = analytics.summarise(db, plan.filters)
    scope = _phrase(plan.filters)
    if plan.measure == "headcount":
        return f"Headcount {scope}: {stats.headcount:,}.", None
    if stats.usd is None:
        return _nobody(plan.filters), None

    measure = plan.measure or "median"
    answer = f"{MEASURE_LABELS[measure]} {scope}: {_amount(stats, measure)}."
    if plan.measure is None:
        answer += (
            f" Salaries run from {_usd(stats.usd.minimum)} to {_usd(stats.usd.maximum)}"
            f" across {stats.headcount:,} employees."
        )
    measures: list[Measure] = ["median", "average", "minimum", "maximum", "total"]
    columns = ["Measure", "US dollars"]
    rows = [[MEASURE_LABELS[name], _usd(getattr(stats.usd, name))] for name in measures]
    if stats.local and stats.currency != "USD":
        columns.append(f"In {stats.currency}")
        for name, row in zip(measures, rows, strict=True):
            row.append(f"{getattr(stats.local, name):,}")
    return answer, AnswerTable(columns=columns, rows=rows)


def _compare_groups(db: Session, plan: QueryPlan) -> Answer:
    measure = plan.measure or "median"
    groups = analytics.break_down(db, plan.filters, plan.group_by)
    if not groups:
        return _nobody(plan.filters), None

    def value(stats: PayStats) -> int:
        return stats.headcount if measure == "headcount" else getattr(stats.usd, measure)

    def shown(stats: PayStats) -> str:
        amount = f"{value(stats):,}" if measure == "headcount" else _usd(value(stats))
        return f"{stats.name} ({amount})"

    ranked = sorted(groups, key=value, reverse=plan.order == "highest")
    opposite = "lowest" if plan.order == "highest" else "highest"
    answer = (
        f"{MEASURE_LABELS[measure]} by {DIMENSION_LABELS[plan.group_by].lower()}"
        f" {_phrase(plan.filters)}: {plan.order} for {shown(ranked[0])}"
    )
    if len(ranked) > 1:
        answer += f", {opposite} for {shown(ranked[-1])}"
    answer += "."
    return answer, AnswerTable(
        columns=[
            DIMENSION_LABELS[plan.group_by],
            "Employees",
            "Median",
            "Average",
            "Lowest",
            "Highest",
            "Total payroll",
        ],
        rows=[
            [
                stats.name,
                f"{stats.headcount:,}",
                _usd(stats.usd.median),
                _usd(stats.usd.average),
                _usd(stats.usd.minimum),
                _usd(stats.usd.maximum),
                _usd(stats.usd.total),
            ]
            for stats in ranked[: plan.limit]
        ],
    )


def _list_earners(db: Session, plan: QueryPlan) -> Answer:
    query = EmployeeQuery(
        **plan.filters.model_dump(),
        sort="-salary_usd" if plan.order == "highest" else "salary_usd",
        page_size=plan.limit or DEFAULT_EARNERS,
    )
    employees, total = list_employees(db, query)
    if not employees:
        return _nobody(plan.filters), None
    first = employees[0]
    answer = (
        f"{plan.order.capitalize()} paid {_phrase(plan.filters)}: {first.full_name},"
        f" {first.job_title}, {_usd(first.salary_usd)}."
        f" Showing {len(employees):,} of {total:,}."
    )
    return answer, AnswerTable(
        columns=["Name", "Job title", "Country", "Salary", "US dollars"],
        rows=[
            [
                employee.full_name,
                employee.job_title,
                employee.country,
                f"{employee.currency} {employee.salary:,}",
                _usd(employee.salary_usd),
            ]
            for employee in employees
        ],
    )


def _show_bands(db: Session, plan: QueryPlan) -> Answer:
    bands = analytics.salary_bands(db, plan.filters)
    total = sum(band.headcount for band in bands)
    if not total:
        return _nobody(plan.filters), None
    largest = max(bands, key=lambda band: band.headcount)
    answer = (
        f"Most common salary band {_phrase(plan.filters)}: {largest.label},"
        f" with {largest.headcount:,} of {total:,} employees."
    )
    return answer, AnswerTable(
        columns=["Salary band", "Employees", "Share"],
        rows=[
            [band.label, f"{band.headcount:,}", f"{band.headcount / total:.0%}"] for band in bands
        ],
    )


def _describe(plan: QueryPlan) -> str:
    """Say how the question was read, so a wrong reading is easy to spot."""
    if plan.intent == "earners":
        subject = f"{plan.order.capitalize()} paid employees"
    elif plan.intent == "bands":
        subject = "Salary bands"
    else:
        subject = MEASURE_LABELS[plan.measure] if plan.measure else "Pay summary"
    parts = [subject]
    if plan.group_by:
        parts.append(f"by {DIMENSION_LABELS[plan.group_by].lower()}")
    if plan.intent == "figures" and plan.group_by and plan.limit:
        parts.append(f"{plan.limit} {plan.order}")
    parts.append(_scope(plan.filters))
    return " · ".join(parts)


def _scope(filters: EmployeeFilters) -> str:
    parts = [*filters.job_title, *filters.department, *filters.country]
    if filters.q:
        parts.append(f"name or email containing “{filters.q}”")
    if filters.min_salary_usd is not None:
        parts.append(f"{_usd(filters.min_salary_usd)} or more")
    if filters.max_salary_usd is not None:
        parts.append(f"{_usd(filters.max_salary_usd)} or less")
    return ", ".join(parts) or "all employees"


def _phrase(filters: EmployeeFilters) -> str:
    """The same scope as part of a sentence: "for Engineering in India"."""
    who = [*filters.job_title, *filters.department]
    limits = []
    if filters.min_salary_usd is not None:
        limits.append(f"at least {_usd(filters.min_salary_usd)}")
    if filters.max_salary_usd is not None:
        limits.append(f"at most {_usd(filters.max_salary_usd)}")

    parts = []
    if who:
        parts.append(f"for {' and '.join(who)}")
    elif limits or filters.q or not filters.country:
        parts.append("for employees" if limits or filters.q else "for all employees")
    if filters.country:
        parts.append(f"in {' and '.join(filters.country)}")
    if filters.q:
        parts.append(f"matching “{filters.q}”")
    if limits:
        parts.append(f"earning {' and '.join(limits)}")
    return " ".join(parts)


def _nobody(filters: EmployeeFilters) -> str:
    return f"No employees match: {_scope(filters)}."


def _amount(stats: PayStats, measure: Measure) -> str:
    amount = _usd(getattr(stats.usd, measure))
    if stats.local and stats.currency != "USD":
        amount += f" ({stats.currency} {getattr(stats.local, measure):,})"
    return amount


def _usd(amount: int) -> str:
    return f"${amount:,}"
