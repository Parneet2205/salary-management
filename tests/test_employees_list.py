import pytest


def names(client, **params):
    response = client.get("/api/employees", params=params)
    assert response.status_code == 200, response.text
    return [employee["full_name"] for employee in response.json()["items"]]


@pytest.fixture
def team(add):
    add(full_name="Asha", country="India", salary=2_000_000)  # $24,000
    add(full_name="Bruno", country="Brazil", salary=200_000)  # $36,000
    add(full_name="Carl", country="United States", salary=120_000)
    add(
        full_name="Dana",
        country="United States",
        department="Sales",
        job_title="Account Executive",
        salary=90_000,
    )


def test_an_empty_database_gives_an_empty_page(client):
    assert client.get("/api/employees").json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "page_size": 25,
    }


@pytest.mark.parametrize("sort", ["salary_usd", "-salary_usd"])
def test_pages_keep_a_fixed_order_when_the_sort_value_is_equal(client, add, sort):
    expected = [add(full_name="Same Name", salary=2_000_000) for _ in range(7)]

    pages = [
        client.get("/api/employees", params={"sort": sort, "page_size": 3, "page": page}).json()
        for page in (1, 2, 3, 4)
    ]

    assert [len(page["items"]) for page in pages] == [3, 3, 1, 0]
    assert all(page["total"] == 7 for page in pages)
    assert [employee["id"] for page in pages for employee in page["items"]] == expected


@pytest.mark.usefixtures("team")
@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"country": "United States"}, ["Carl", "Dana"]),
        ({"country": ["India", "Brazil"]}, ["Asha", "Bruno"]),
        ({"department": "Sales"}, ["Dana"]),
        ({"job_title": "Software Engineer"}, ["Asha", "Bruno", "Carl"]),
        ({"country": "United States", "department": "Engineering"}, ["Carl"]),
        ({"min_salary_usd": 36_000, "max_salary_usd": 90_000}, ["Bruno", "Dana"]),
        ({"min_salary_usd": 90_000, "max_salary_usd": 36_000}, []),
        ({"q": "AR"}, ["Carl"]),
        ({"q": "person2@"}, ["Bruno"]),
        ({"q": "  carl "}, ["Carl"]),
        ({"q": "nobody"}, []),
    ],
)
def test_filters_combine_with_and(client, params, expected):
    assert names(client, **params) == expected


def test_search_treats_wildcards_as_plain_text(client, add):
    add(full_name="100% Real")
    add(full_name="Someone Else")

    assert names(client, q="%") == ["100% Real"]
    assert names(client, q="_") == []


@pytest.mark.usefixtures("team")
def test_sorting_by_salary_compares_dollars_not_local_amounts(client):
    # Asha has the largest number (2,000,000 rupees) and the smallest salary.
    assert names(client, sort="-salary_usd") == ["Carl", "Dana", "Bruno", "Asha"]
    assert names(client, sort="salary_usd") == ["Asha", "Bruno", "Dana", "Carl"]


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": 10**20},
        {"page_size": 0},
        {"page_size": 101},
        {"sort": "password"},
        {"country": "Atlantis"},
        {"min_salary_usd": -1},
        {"countries": "India"},  # a misspelt filter must not return everyone
    ],
)
def test_invalid_query_is_rejected(client, params):
    assert client.get("/api/employees", params=params).status_code == 422
