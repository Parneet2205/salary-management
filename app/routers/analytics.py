from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.analytics import Dimension, PayStats, SalaryBand
from app.schemas.employee import EmployeeFilters
from app.services import analytics as service

router = APIRouter(prefix="/analytics", tags=["analytics"])

Db = Annotated[Session, Depends(get_db)]
Filters = Annotated[EmployeeFilters, Query()]


@router.get("/summary")
def summary(filters: Filters, db: Db) -> PayStats:
    return service.summarise(db, filters)


@router.get("/breakdown/{dimension}")
def breakdown(dimension: Dimension, filters: Filters, db: Db) -> list[PayStats]:
    return service.break_down(db, filters, dimension)


@router.get("/bands")
def bands(filters: Filters, db: Db) -> list[SalaryBand]:
    return service.salary_bands(db, filters)
