from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app import main
from app.reference import COUNTRY_CURRENCY, USD_RATES, to_usd


@pytest.mark.parametrize(
    ("salary", "currency", "expected"),
    [
        (100_000, "USD", 100_000),
        (2_500_000, "INR", 30_000),
        (8_000_000, "JPY", 53_600),
        (50, "AUD", 33),  # 32.50 rounds up, not to the nearest even number
    ],
)
def test_dollar_conversion(salary, currency, expected):
    assert to_usd(salary, currency) == expected


def test_every_country_has_a_planning_rate():
    assert set(COUNTRY_CURRENCY.values()) == set(USD_RATES)
    assert all(rate > Decimal(0) for rate in USD_RATES.values())


def test_reference_lists_the_choices_for_the_forms(client):
    reference = client.get("/api/reference").json()

    assert {"name": "India", "currency": "INR", "usd_rate": 0.012} in reference["countries"]
    assert {"name": "Data", "job_titles": ["Data Analyst", "Data Scientist"]} in (
        reference["departments"]
    )
    assert reference["example_questions"]


def test_health_checks_the_database(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_starting_the_app_creates_the_tables(engine, monkeypatch):
    monkeypatch.setattr(main, "engine", engine)
    main.Base.metadata.drop_all(engine)

    with TestClient(main.create_app()), engine.connect() as connection:
        assert engine.dialect.has_table(connection, "employees")


def test_the_built_frontend_is_served_next_to_the_api(tmp_path, monkeypatch):
    (tmp_path / "index.html").write_text("<title>ACME</title>")
    monkeypatch.setattr(main, "FRONTEND_BUILD", tmp_path)
    client = TestClient(main.create_app())

    assert "ACME" in client.get("/").text
    assert client.get("/api/reference").status_code == 200
    assert client.get("/api/nothing-here").status_code == 404
