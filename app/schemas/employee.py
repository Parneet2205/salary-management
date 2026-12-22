from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from app.reference import (
    COUNTRY_CURRENCY,
    DEPARTMENT_TITLES,
    JOB_TITLES,
    MAX_SALARY_USD,
    MIN_SALARY_USD,
    to_usd,
)

Country = Literal[*COUNTRY_CURRENCY]
Department = Literal[*DEPARTMENT_TITLES]
JobTitle = Literal[*JOB_TITLES]

SORT_COLUMNS = ("full_name", "country", "department", "job_title", "salary_usd")
SortKey = Literal[*SORT_COLUMNS, *(f"-{column}" for column in SORT_COLUMNS)]

# Far above any real value, far below what SQLite can store.
AMOUNT_LIMIT = 1_000_000_000
Amount = Annotated[int, Field(ge=0, le=AMOUNT_LIMIT)]


class EmployeeIn(BaseModel):
    """What the HR Manager enters. Currency and the dollar amount are worked out by the server."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    full_name: str = Field(min_length=1, max_length=100)
    email: Annotated[
        str,
        Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
        AfterValidator(str.lower),
    ]
    country: Country
    department: Department
    job_title: JobTitle
    salary: int = Field(gt=0, le=AMOUNT_LIMIT, description="Yearly, in the country's currency")

    @field_validator("job_title")
    @classmethod
    def title_belongs_to_department(cls, job_title: str, info: ValidationInfo) -> str:
        department = info.data.get("department")
        if department and job_title not in DEPARTMENT_TITLES[department]:
            raise ValueError(f"{job_title} is not a job title in {department}")
        return job_title

    @field_validator("salary")
    @classmethod
    def salary_is_plausible(cls, salary: int, info: ValidationInfo) -> int:
        country = info.data.get("country")
        if country is None:
            return salary
        currency = COUNTRY_CURRENCY[country]
        salary_usd = to_usd(salary, currency)
        if not MIN_SALARY_USD <= salary_usd <= MAX_SALARY_USD:
            raise ValueError(
                f"{currency} {salary:,} a year is about ${salary_usd:,}. "
                f"Expected ${MIN_SALARY_USD:,} to ${MAX_SALARY_USD:,}; check the currency"
            )
        return salary


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    country: str
    department: str
    job_title: str
    currency: str
    salary: int
    salary_usd: int


class EmployeeFilters(BaseModel):
    # An unknown filter is an error: ignoring a typo would silently count the wrong people.
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    q: str = Field("", max_length=100, description="Part of a name or email")
    country: list[Country] = []
    department: list[Department] = []
    job_title: list[JobTitle] = []
    min_salary_usd: Amount | None = None
    max_salary_usd: Amount | None = None


class EmployeeQuery(EmployeeFilters):
    sort: SortKey = "full_name"
    page: int = Field(1, ge=1, le=1_000_000)
    page_size: int = Field(25, ge=1, le=100)


class EmployeePage(BaseModel):
    items: list[EmployeeOut]
    total: int
    page: int
    page_size: int
