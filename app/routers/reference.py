from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import get_db
from app.reference import COUNTRY_CURRENCY, DEPARTMENT_TITLES, USD_RATES
from app.schemas.reference import CountryOut, DepartmentOut, ReferenceOut
from app.services.ask import EXAMPLE_QUESTIONS

router = APIRouter(tags=["reference"])


@router.get("/reference")
def reference() -> ReferenceOut:
    """The choices behind every drop-down in the UI."""
    return ReferenceOut(
        countries=[
            CountryOut(name=country, currency=currency, usd_rate=float(USD_RATES[currency]))
            for country, currency in COUNTRY_CURRENCY.items()
        ],
        departments=[
            DepartmentOut(name=department, job_titles=titles)
            for department, titles in DEPARTMENT_TITLES.items()
        ],
        example_questions=EXAMPLE_QUESTIONS,
    )


@router.get("/health")
def health(db: Annotated[Session, Depends(get_db)]) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
