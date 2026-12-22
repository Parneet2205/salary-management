from typing import Any

from sqlalchemy import Select, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Employee
from app.reference import COUNTRY_CURRENCY, to_usd
from app.schemas.employee import EmployeeFilters, EmployeeIn, EmployeeQuery


class DuplicateEmailError(Exception):
    pass


def apply_filters(statement: Select[Any], filters: EmployeeFilters) -> Select[Any]:
    """The one definition of who is counted, shared by the table, the insights and Ask."""
    if filters.q:
        statement = statement.where(
            or_(
                Employee.full_name.icontains(filters.q, autoescape=True),
                Employee.email.icontains(filters.q, autoescape=True),
            )
        )
    if filters.country:
        statement = statement.where(Employee.country.in_(filters.country))
    if filters.department:
        statement = statement.where(Employee.department.in_(filters.department))
    if filters.job_title:
        statement = statement.where(Employee.job_title.in_(filters.job_title))
    if filters.min_salary_usd is not None:
        statement = statement.where(Employee.salary_usd >= filters.min_salary_usd)
    if filters.max_salary_usd is not None:
        statement = statement.where(Employee.salary_usd <= filters.max_salary_usd)
    return statement


def list_employees(db: Session, query: EmployeeQuery) -> tuple[list[Employee], int]:
    """Return one page of employees and the number that match in total."""
    total = db.scalar(apply_filters(select(func.count(Employee.id)), query)) or 0

    column = getattr(Employee, query.sort.removeprefix("-"))
    direction = column.desc() if query.sort.startswith("-") else column.asc()
    page = (
        apply_filters(select(Employee), query)
        # The id settles ties. Without it, rows could repeat or vanish between pages.
        .order_by(direction, Employee.id)
        .limit(query.page_size)
        .offset((query.page - 1) * query.page_size)
    )
    return list(db.scalars(page)), total


def create_employee(db: Session, data: EmployeeIn) -> Employee:
    return _save(db, Employee(), data)


def update_employee(db: Session, employee: Employee, data: EmployeeIn) -> Employee:
    return _save(db, employee, data)


def delete_employee(db: Session, employee: Employee) -> None:
    db.delete(employee)
    db.commit()


def _save(db: Session, employee: Employee, data: EmployeeIn) -> Employee:
    for field, value in data.model_dump().items():
        setattr(employee, field, value)
    employee.currency = COUNTRY_CURRENCY[data.country]
    employee.salary_usd = to_usd(data.salary, employee.currency)
    db.add(employee)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise DuplicateEmailError(data.email) from error
    return employee
