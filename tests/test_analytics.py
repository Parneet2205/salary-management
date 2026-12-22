import statistics

import pytest
from sqlalchemy import text

from app.schemas.employee import EmployeeFilters
from app.services import analytics
from scripts.seed import generate_employees, seed_database


@pytest.fixture
def pay_us(add):
    def _pay_us(*salaries):
        for salary in salaries:
            add(country="United States", salary=salary)

    return _pay_us


@pytest.mark.parametrize(
    ("salaries", "median"),
    [
        ([70_000], 70_000),
        ([50_000, 90_000], 70_000),
        ([90_000, 50_000, 60_000], 60_000),
        ([50_000, 60_000, 80_000, 500_000], 70_000),
        ([60_000, 60_000, 60_000, 90_000], 60_000),
    ],
)
def test_median_of_odd_even_and_repeated_salaries(client, pay_us, salaries, median):
    pay_us(*salaries)
    assert client.get("/api/analytics/summary").json()["usd"]["median"] == median


def test_median_across_currencies_ranks_people_by_dollars(client, add):
    add(country="India", salary=2_000_000)  # the largest number, but only $24,000
    add(country="Germany", salary=60_000)  # $66,000
    add(country="United States", salary=100_000)

    assert client.get("/api/analytics/summary").json()["usd"]["median"] == 66_000


def test_summary_reports_every_figure(client, pay_us):
    pay_us(50_000, 60_000, 100_000)

    summary = client.get("/api/analytics/summary").json()

    assert summary["headcount"] == 3
    assert summary["usd"] == {
        "median": 60_000,
        "average": 70_000,
        "minimum": 50_000,
        "maximum": 100_000,
        "total": 210_000,
    }


def test_local_figures_appear_only_when_everyone_shares_a_currency(client, add):
    add(country="Germany", salary=50_000)
    add(country="Netherlands", salary=70_000)

    euros = client.get("/api/analytics/summary").json()
    assert (euros["currency"], euros["local"]["average"]) == ("EUR", 60_000)

    add(country="Japan", salary=8_000_000)
    mixed = client.get("/api/analytics/summary").json()
    assert (mixed["currency"], mixed["local"]) == (None, None)


def test_summary_of_nobody_has_no_figures(client):
    summary = client.get("/api/analytics/summary").json()
    assert (summary["headcount"], summary["usd"], summary["local"]) == (0, None, None)


def test_breakdown_lists_the_highest_median_first(client, add):
    add(country="India", salary=2_000_000)
    add(country="United States", salary=100_000)
    add(country="United States", salary=140_000)

    groups = client.get("/api/analytics/breakdown/country").json()

    assert [(group["name"], group["headcount"], group["usd"]["median"]) for group in groups] == [
        ("United States", 2, 120_000),
        ("India", 1, 24_000),
    ]


def test_filters_apply_to_every_insight(client, add):
    add(country="India", salary=2_000_000)
    add(country="United States", salary=100_000)
    india = {"country": "India"}

    assert client.get("/api/analytics/summary", params=india).json()["headcount"] == 1
    titles = client.get("/api/analytics/breakdown/job_title", params=india).json()
    assert [title["headcount"] for title in titles] == [1]
    bands = client.get("/api/analytics/bands", params=india).json()
    assert sum(band["headcount"] for band in bands) == 1


def test_an_unknown_breakdown_or_filter_is_rejected(client):
    assert client.get("/api/analytics/breakdown/email").status_code == 422
    assert client.get("/api/analytics/summary", params={"county": "India"}).status_code == 422


def test_a_salary_on_a_band_edge_belongs_to_the_higher_band(client, pay_us):
    pay_us(24_999, 25_000, 199_999, 200_000, 900_000)

    bands = client.get("/api/analytics/bands").json()

    assert [(band["label"], band["headcount"]) for band in bands] == [
        ("Under $25k", 1),
        ("$25k-50k", 1),
        ("$50k-75k", 0),
        ("$75k-100k", 0),
        ("$100k-125k", 0),
        ("$125k-150k", 0),
        ("$150k-175k", 0),
        ("$175k-200k", 1),
        ("$200k+", 2),
    ]


def test_sql_figures_match_python_on_the_full_seed(engine, db):
    """Compute every country's figures a second way, from the same 10,000 rows."""
    seed_database(engine)
    rows = generate_employees()

    groups = analytics.break_down(db, EmployeeFilters(), "country")

    assert sum(group.headcount for group in groups) == len(rows)
    for group in groups:
        for figures, column in ((group.usd, "salary_usd"), (group.local, "salary")):
            salaries = [row[column] for row in rows if row["country"] == group.name]
            assert group.headcount == len(salaries)
            assert figures.median == round(statistics.median(salaries))
            assert figures.average == round(sum(salaries) / len(salaries))
            assert (figures.minimum, figures.maximum) == (min(salaries), max(salaries))
            assert figures.total == sum(salaries)


@pytest.mark.parametrize(
    ("where", "index"),
    [
        ("country = 'India'", "ix_employees_country_salary"),
        ("department = 'Sales'", "ix_employees_department_salary"),
        ("job_title = 'Recruiter'", "ix_employees_job_title_salary"),
        ("salary_usd >= 200000", "ix_employees_salary"),
    ],
)
def test_filters_use_an_index(db, where, index):
    plan = db.execute(text(f"EXPLAIN QUERY PLAN SELECT * FROM employees WHERE {where}")).all()
    assert index in plan[0].detail
