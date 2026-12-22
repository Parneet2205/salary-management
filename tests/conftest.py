from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app
from app.schemas.employee import EmployeeIn
from app.services.employees import create_employee

AddEmployee = Callable[..., dict[str, Any]]


@pytest.fixture(autouse=True)
def no_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests never call the network, even on a machine that has a key set."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(db: Session) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app)


@pytest.fixture
def payload() -> dict[str, Any]:
    return {
        "full_name": "Priya Sharma",
        "email": "priya.sharma@acme.example",
        "country": "India",
        "department": "Engineering",
        "job_title": "Software Engineer",
        "salary": 2_500_000,
    }


@pytest.fixture
def add(db: Session, payload: dict[str, Any]) -> AddEmployee:
    """Add an employee, changing only what the test cares about."""
    count = 0

    def _add(**changes: Any) -> int:
        nonlocal count
        count += 1
        data = {**payload, "email": f"person{count}@acme.example", **changes}
        return create_employee(db, EmployeeIn(**data)).id

    return _add
