from sqlalchemy import CheckConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (
        CheckConstraint("salary > 0", name="ck_salary_positive"),
        # Each index leads with a filter column. salary_usd comes second so that "highest paid
        # in India" reads the first rows of the index instead of sorting everyone in India.
        Index("ix_employees_country_salary", "country", "salary_usd"),
        Index("ix_employees_department_salary", "department", "salary_usd"),
        Index("ix_employees_job_title_salary", "job_title", "salary_usd"),
        Index("ix_employees_salary", "salary_usd"),
        Index("ix_employees_full_name", "full_name"),
        # Never reuse the id of a deleted employee: an old browser tab could edit a new person.
        {"sqlite_autoincrement": True},
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    country: Mapped[str]
    department: Mapped[str]
    job_title: Mapped[str]
    currency: Mapped[str]
    salary: Mapped[int]  # yearly, whole units of `currency`
    salary_usd: Mapped[int]  # `salary` at the planning rate, so currencies can be compared
