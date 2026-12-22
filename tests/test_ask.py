import json

import anthropic
import httpx2
import pytest

from app.schemas.ask import QueryPlan
from app.schemas.employee import EmployeeFilters
from app.services import question_llm
from app.services.ask import EXAMPLE_QUESTIONS
from app.services.question_parser import QuestionNotUnderstoodError, parse_question


def plan(intent="figures", *, measure=None, group_by=None, order="highest", limit=None, **filters):
    return QueryPlan(
        intent=intent,
        measure=measure,
        group_by=group_by,
        order=order,
        limit=limit,
        filters=EmployeeFilters(**filters),
    )


ENGINEER_IN_INDIA = {"country": ["India"], "job_title": ["Software Engineer"]}


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        # one figure
        ("What is the median salary in Germany?", plan(measure="median", country=["Germany"])),
        ("how much do software engineers earn in India", plan(**ENGINEER_IN_INDIA)),
        ("India's average salary", plan(measure="average", country=["India"])),
        ("average and median pay in the UK", plan(country=["United Kingdom"])),
        ("total payroll", plan(measure="total")),
        ("What is the highest salary in Japan?", plan(measure="maximum", country=["Japan"])),
        ("give us the average salary", plan(measure="average")),
        ("average salary in the US", plan(measure="average", country=["United States"])),
        # the longest title wins, and a department name is not a request to compare departments
        ("senior software engineer pay", plan(job_title=["Senior Software Engineer"])),
        (
            "cost of the Engineering department",
            plan(measure="total", department=["Engineering"]),
        ),
        # comparisons
        ("which country pays the most", plan(group_by="country")),
        (
            "which department has the lowest average salary",
            plan(measure="average", group_by="department", order="lowest"),
        ),
        (
            "which department has the fewest people",
            plan(measure="headcount", group_by="department", order="lowest"),
        ),
        ("highest salary in each country", plan(measure="maximum", group_by="country")),
        ("highest paying countries", plan(group_by="country")),
        (
            "top 3 job titles by median pay",
            plan(measure="median", group_by="job_title", limit=3),
        ),
        ("compare Germany and India", plan(group_by="country", country=["Germany", "India"])),
        # people
        ("Who earns the most in Finance?", plan("earners", limit=5, department=["Finance"])),
        ("top three earners", plan("earners", limit=3)),
        (
            "10 lowest-paid recruiters",
            plan("earners", order="lowest", limit=10, job_title=["Recruiter"]),
        ),
        ("top 5 salaries in Brazil", plan("earners", limit=5, country=["Brazil"])),
        ("who earns more than 250k", plan("earners", limit=5, min_salary_usd=250_000)),
        # salary limits
        ("how many people earn over $1.5m", plan(measure="headcount", min_salary_usd=1_500_000)),
        (
            "how many people earn between $50,000 and 80k",
            plan(measure="headcount", min_salary_usd=50_000, max_salary_usd=80_000),
        ),
        # bands
        ("salary bands in India", plan("bands", country=["India"])),
        ("how is pay distributed in sales", plan("bands", department=["Sales"])),
    ],
)
def test_question_is_read_as(question, expected):
    assert parse_question(question) == expected


@pytest.mark.parametrize(
    ("question", "reason"),
    [
        ("average salary in France", "“france”"),
        ("average salary for women", "“women”"),
        ("average salary excluding India", "“excluding”"),
        ("what does Priya Sharma earn", "“priya sharma”"),
        ("how many people earn more than average", "“more than”"),
        ("who earns over €50k", "“over €50k”"),
        ("countries with over 1,000 employees", "“over 1000”"),
        ("average salary by country and department", "one at a time"),
        ("top earners by country", "one group at a time"),
        ("salary bands by country", "one group at a time"),
        ("highest and lowest salary", "one at a time"),
        ("top 500 earners", "from 1 to 50"),
        ("what is the", "not look like a question about pay"),
        ("", "not look like a question about pay"),
    ],
)
def test_a_question_that_is_not_fully_understood_is_refused(question, reason):
    with pytest.raises(QuestionNotUnderstoodError, match=reason):
        parse_question(question)


def ask(client, question):
    response = client.post("/api/ask", json={"question": question})
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize("question", EXAMPLE_QUESTIONS)
def test_every_suggested_question_is_understood(client, question):
    assert ask(client, question)["understood"]


def test_answer_gives_dollars_local_currency_and_how_it_was_read(client, add):
    add(country="India", salary=2_000_000)
    add(country="India", salary=3_000_000)
    add(country="United States", salary=100_000)

    reply = ask(client, "median salary in India")

    assert reply["answer"] == "Median salary in India: $30,000 (INR 2,500,000)."
    assert reply["read_as"] == "Median salary · India"
    assert reply["read_by"] == "rules"
    assert ["Highest salary", "$36,000", "3,000,000"] in reply["table"]["rows"]


def test_summary_answer_includes_range_and_headcount(client, add):
    add(country="United States", salary=80_000)
    add(country="United States", salary=120_000)

    assert ask(client, "software engineer pay")["answer"] == (
        "Median salary for Software Engineer: $100,000."
        " Salaries run from $80,000 to $120,000 across 2 employees."
    )


def test_comparison_names_both_ends_and_respects_the_limit(client, add):
    add(country="India", salary=2_000_000)
    add(country="Brazil", salary=200_000)
    add(country="United States", salary=100_000)

    reply = ask(client, "top 2 countries by average salary")

    assert reply["answer"] == (
        "Average salary by country for all employees:"
        " highest for United States ($100,000), lowest for India ($24,000)."
    )
    assert [row[0] for row in reply["table"]["rows"]] == ["United States", "Brazil"]


def test_headcount_comparison(client, add):
    add(country="India")
    add(country="India")
    add(country="Germany", salary=60_000)

    assert (
        "lowest for Germany (1), highest for India (2)"
        in (ask(client, "which country has the fewest employees")["answer"])
    )


def test_earners_are_listed_in_order(client, add):
    add(full_name="Middle", country="United States", salary=90_000)
    add(full_name="Top", country="United States", salary=150_000)
    add(full_name="Low", country="India", salary=1_000_000)

    highest = ask(client, "top 2 earners")
    assert highest["answer"].startswith("Highest paid for all employees: Top, Software Engineer")
    assert highest["answer"].endswith("Showing 2 of 3.")
    assert [row[0] for row in highest["table"]["rows"]] == ["Top", "Middle"]

    lowest = ask(client, "lowest paid employees")
    assert lowest["table"]["rows"][0] == [
        "Low",
        "Software Engineer",
        "India",
        "INR 1,000,000",
        "$12,000",
    ]


def test_bands_answer_shows_shares(client, add):
    add(country="United States", salary=60_000)
    add(country="United States", salary=70_000)
    add(country="United States", salary=250_000)

    reply = ask(client, "salary bands in the US")

    assert "$50k-75k, with 2 of 3 employees" in reply["answer"]
    assert ["$200k+", "1", "33%"] in reply["table"]["rows"]


@pytest.mark.parametrize(
    "question",
    ["median salary in India", "pay by country in India", "top earners in India", "bands in India"],
)
def test_a_question_that_matches_nobody_says_so(client, question):
    reply = ask(client, question)
    assert reply["understood"]
    assert reply["answer"] == "No employees match: India."


def test_headcount_of_nobody_is_zero(client):
    assert ask(client, "how many employees in India")["answer"] == "Headcount in India: 0."


def test_an_unclear_question_gets_a_reason_and_no_number(client):
    reply = ask(client, "average salary in France")
    assert reply == {
        "understood": False,
        "answer": "I did not understand: “france”.",
        "read_as": None,
        "read_by": None,
        "table": None,
    }


@pytest.mark.parametrize("question", ["", "x" * 301])
def test_question_length_is_limited(client, question):
    assert client.post("/api/ask", json={"question": question}).status_code == 422


@pytest.fixture
def claude(monkeypatch):
    """Replace the network with a canned Claude reply, and record what was sent."""
    sent = []

    def configure(status=200, plan=None):
        def handler(request: httpx2.Request) -> httpx2.Response:
            sent.append(json.loads(request.content))
            message = {
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "claude-opus-5-5",
                "content": [{"type": "text", "text": json.dumps({"plan": plan})}],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 1, "output_tokens": 1},
            }
            return httpx2.Response(status, json=message)

        real_client = anthropic.Anthropic
        monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
        monkeypatch.setattr(
            anthropic,
            "Anthropic",
            lambda **options: real_client(
                **options | {"max_retries": 0},
                http_client=anthropic.DefaultHttpxClient(transport=httpx2.MockTransport(handler)),
            ),
        )
        return sent

    return configure


def test_llm_reads_what_the_rules_cannot_and_sql_gives_the_number(client, add, claude):
    add(country="India", salary=2_000_000)
    sent = claude(
        plan={"intent": "figures", "measure": "average", "filters": {"country": ["India"]}}
    )

    reply = ask(client, "what does the average person on our Indian payroll take home")

    assert reply["read_by"] == "llm"
    assert reply["answer"] == "Average salary in India: $24,000 (INR 2,000,000)."
    assert "24,000" not in json.dumps(sent)  # no salary leaves the server


def test_llm_is_not_called_when_the_rules_understand(client, claude):
    sent = claude()
    assert ask(client, "total payroll by country")["read_by"] == "rules"
    assert sent == []


@pytest.mark.parametrize(
    "reply",
    [
        {"plan": None},  # the model says it cannot express the question
        {"plan": {"intent": "figures", "filters": {"country": ["France"]}}},  # an invalid plan
        {"plan": {"intent": "bands", "group_by": "country"}},  # a comparison we cannot show
        {"status": 500},
    ],
)
def test_when_the_llm_cannot_help_the_question_is_still_refused(client, claude, reply):
    claude(**reply)
    result = ask(client, "average salary in France")
    assert (result["understood"], result["answer"]) == (False, "I did not understand: “france”.")


def test_llm_is_off_without_a_key():
    assert question_llm.read_question("anything") is None
