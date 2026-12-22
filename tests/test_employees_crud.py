import pytest


def test_create_returns_the_employee_with_currency_and_dollar_amount(client, payload):
    response = client.post("/api/employees", json=payload)

    assert response.status_code == 201
    created = response.json()
    assert created["currency"] == "INR"
    assert created["salary"] == 2_500_000
    assert created["salary_usd"] == 30_000  # 2,500,000 x 0.012
    assert client.get(f"/api/employees/{created['id']}").json() == created


def test_create_trims_the_name_and_lowercases_the_email(client, payload):
    payload |= {"full_name": "  Priya Sharma ", "email": "Priya.Sharma@ACME.example"}

    created = client.post("/api/employees", json=payload).json()

    assert created["full_name"] == "Priya Sharma"
    assert created["email"] == "priya.sharma@acme.example"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("full_name", "   "),
        ("full_name", "x" * 101),
        ("email", "not-an-email"),
        ("email", "two@at@acme.example"),
        ("country", "France"),
        ("department", "Eng"),
        ("job_title", "Wizard"),
        ("salary", 0),
        ("salary", -5),
        ("salary", 2_500_000.5),
        ("salary", "lots"),
        ("salary", None),
        ("salary", 10**30),
    ],
)
def test_create_rejects_an_invalid_field_and_names_it(client, payload, field, value):
    response = client.post("/api/employees", json=payload | {field: value})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]
    assert client.get("/api/employees").json()["total"] == 0


def test_create_rejects_a_missing_field(client, payload):
    del payload["salary"]
    assert client.post("/api/employees", json=payload).status_code == 422


def test_create_rejects_a_job_title_from_another_department(client, payload):
    response = client.post("/api/employees", json=payload | {"job_title": "Recruiter"})

    assert response.status_code == 422
    error = response.json()["detail"][0]
    assert error["loc"] == ["body", "job_title"]
    assert "Recruiter is not a job title in Engineering" in error["msg"]


@pytest.mark.parametrize(
    ("country", "salary"),
    [
        ("United States", 2_500_000),  # a rupee amount typed for someone in the US
        ("India", 50_000),  # a dollar amount typed for someone in India
    ],
)
def test_create_rejects_a_salary_that_looks_like_the_wrong_currency(
    client, payload, country, salary
):
    response = client.post("/api/employees", json=payload | {"country": country, "salary": salary})

    assert response.status_code == 422
    assert "check the currency" in response.json()["detail"][0]["msg"]


def test_client_cannot_set_the_dollar_amount(client, payload):
    response = client.post("/api/employees", json=payload | {"salary_usd": 1})
    assert response.status_code == 422


def test_create_rejects_an_email_already_in_use_whatever_its_case(client, payload):
    client.post("/api/employees", json=payload)

    response = client.post("/api/employees", json=payload | {"email": payload["email"].upper()})

    assert response.status_code == 409
    assert "already used" in response.json()["detail"]
    assert client.get("/api/employees").json()["total"] == 1


def test_update_recalculates_currency_and_dollar_amount(client, payload):
    employee_id = client.post("/api/employees", json=payload).json()["id"]

    response = client.put(
        f"/api/employees/{employee_id}", json=payload | {"country": "Germany", "salary": 60_000}
    )

    assert response.status_code == 200
    updated = client.get(f"/api/employees/{employee_id}").json()
    assert updated == response.json()
    assert (updated["currency"], updated["salary_usd"]) == ("EUR", 66_000)


def test_update_can_keep_the_same_email(client, payload):
    employee_id = client.post("/api/employees", json=payload).json()["id"]
    response = client.put(f"/api/employees/{employee_id}", json=payload | {"salary": 2_600_000})
    assert response.status_code == 200


def test_update_to_someone_elses_email_changes_nothing(client, add, payload):
    add(email="taken@acme.example")
    employee_id = add(full_name="Original Name")

    response = client.put(
        f"/api/employees/{employee_id}",
        json=payload | {"full_name": "New Name", "email": "taken@acme.example"},
    )

    assert response.status_code == 409
    assert client.get(f"/api/employees/{employee_id}").json()["full_name"] == "Original Name"


def test_delete_removes_only_that_employee(client, add):
    kept, removed = add(), add()

    assert client.delete(f"/api/employees/{removed}").status_code == 204

    assert client.get(f"/api/employees/{removed}").status_code == 404
    assert client.get(f"/api/employees/{kept}").status_code == 200


def test_the_id_of_a_deleted_employee_is_never_reused(client, add):
    old_id = add()
    client.delete(f"/api/employees/{old_id}")
    assert add() != old_id


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_an_unknown_employee_is_404(client, payload, method):
    body = {"json": payload} if method == "put" else {}
    assert getattr(client, method)("/api/employees/999", **body).status_code == 404


def test_an_id_too_large_for_the_database_is_rejected(client):
    assert client.get(f"/api/employees/{10**20}").status_code == 422
