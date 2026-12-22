from typing import Literal

from pydantic import BaseModel

Dimension = Literal["country", "department", "job_title"]


class PayFigures(BaseModel):
    median: int
    average: int
    minimum: int
    maximum: int
    total: int


class PayStats(BaseModel):
    """Pay for one group of employees.

    `local` is filled in only when everyone in the group is paid in the same currency.
    """

    name: str
    headcount: int
    usd: PayFigures | None = None
    currency: str | None = None
    local: PayFigures | None = None


class SalaryBand(BaseModel):
    label: str
    minimum_usd: int
    headcount: int
