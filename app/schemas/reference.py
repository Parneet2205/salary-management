from pydantic import BaseModel


class CountryOut(BaseModel):
    name: str
    currency: str
    usd_rate: float


class DepartmentOut(BaseModel):
    name: str
    job_titles: list[str]


class ReferenceOut(BaseModel):
    countries: list[CountryOut]
    departments: list[DepartmentOut]
    example_questions: list[str]
