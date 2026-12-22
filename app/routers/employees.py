from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Employee
from app.schemas.employee import EmployeeIn, EmployeeOut, EmployeePage, EmployeeQuery
from app.services import employees as service

router = APIRouter(prefix="/employees", tags=["employees"])

Db = Annotated[Session, Depends(get_db)]


def get_employee(employee_id: Annotated[int, Path(ge=1, le=2**31 - 1)], db: Db) -> Employee:
    employee = db.get(Employee, employee_id)
    if employee is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This employee no longer exists")
    return employee


ExistingEmployee = Annotated[Employee, Depends(get_employee)]


def duplicate_email(error: service.DuplicateEmailError) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, f"{error} is already used by another employee")


@router.get("", response_model=EmployeePage)
def list_employees(query: Annotated[EmployeeQuery, Query()], db: Db):
    items, total = service.list_employees(db, query)
    return {"items": items, "total": total, "page": query.page, "page_size": query.page_size}


@router.post("", response_model=EmployeeOut, status_code=status.HTTP_201_CREATED)
def create_employee(data: EmployeeIn, db: Db):
    try:
        return service.create_employee(db, data)
    except service.DuplicateEmailError as error:
        raise duplicate_email(error) from error


@router.get("/{employee_id}", response_model=EmployeeOut)
def read_employee(employee: ExistingEmployee):
    return employee


@router.put("/{employee_id}", response_model=EmployeeOut)
def update_employee(employee: ExistingEmployee, data: EmployeeIn, db: Db):
    try:
        return service.update_employee(db, employee, data)
    except service.DuplicateEmailError as error:
        raise duplicate_email(error) from error


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee: ExistingEmployee, db: Db) -> None:
    service.delete_employee(db, employee)
