import time

from sqlalchemy import func, select

from app.models import Employee
from app.reference import COUNTRY_CURRENCY, DEPARTMENT_TITLES, JOB_TITLES
from app.schemas.employee import EmployeeIn
from scripts import seed


def count(db):
    return db.scalar(select(func.count(Employee.id)))


def test_seed_adds_ten_thousand_employees_quickly(engine, db):
    started = time.perf_counter()

    assert seed.seed_database(engine) == 10_000

    assert time.perf_counter() - started < 5  # takes about 0.2 s; the margin is for slow CI
    assert count(db) == 10_000


def test_every_generated_employee_would_pass_the_api_rules():
    rows = seed.generate_employees()

    for row in rows:
        EmployeeIn(**{field: row[field] for field in EmployeeIn.model_fields})
    assert len({row["email"] for row in rows}) == len(rows)
    assert {row["country"] for row in rows} == set(COUNTRY_CURRENCY)
    assert {row["department"] for row in rows} == set(DEPARTMENT_TITLES)
    assert {row["job_title"] for row in rows} == set(JOB_TITLES)


def test_the_same_employees_are_generated_every_time():
    assert seed.generate_employees(200) == seed.generate_employees(200)


def test_running_twice_adds_nothing_and_keeps_edits(engine, db):
    seed.seed_database(engine, count=20)
    db.delete(db.get(Employee, 1))
    db.commit()

    assert seed.seed_database(engine, count=20) == 0

    assert count(db) == 19


def test_reset_starts_again(engine, db):
    seed.seed_database(engine, count=20)
    assert seed.seed_database(engine, reset=True, count=5) == 5
    assert count(db) == 5


def test_command_line_reports_what_it_did(engine, monkeypatch, capsys):
    monkeypatch.setattr(seed, "engine", engine)

    seed.main([])
    seed.main([])

    first, second = capsys.readouterr().out.splitlines()
    assert first.startswith("Added 10,000 employees")
    assert second.startswith("Employees already exist")
