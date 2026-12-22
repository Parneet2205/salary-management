"""The fixed lists ACME's records are built from. Edit this file to add a country or job title."""

from decimal import ROUND_HALF_UP, Decimal

COUNTRY_CURRENCY = {
    "Australia": "AUD",
    "Brazil": "BRL",
    "Canada": "CAD",
    "Germany": "EUR",
    "India": "INR",
    "Japan": "JPY",
    "Netherlands": "EUR",
    "Singapore": "SGD",
    "United Kingdom": "GBP",
    "United States": "USD",
}

# Planning rates: US dollars per unit of local currency. Deliberately fixed, so a country's
# figures change when pay changes and not when the currency market moves.
USD_RATES = {
    "AUD": Decimal("0.65"),
    "BRL": Decimal("0.18"),
    "CAD": Decimal("0.73"),
    "EUR": Decimal("1.10"),
    "GBP": Decimal("1.30"),
    "INR": Decimal("0.012"),
    "JPY": Decimal("0.0067"),
    "SGD": Decimal("0.76"),
    "USD": Decimal("1"),
}

DEPARTMENT_TITLES = {
    "Customer Support": ["Support Specialist", "Support Manager"],
    "Data": ["Data Analyst", "Data Scientist"],
    "Engineering": [
        "Software Engineer",
        "Senior Software Engineer",
        "QA Engineer",
        "DevOps Engineer",
        "Engineering Manager",
        "Director of Engineering",
    ],
    "Finance": ["Accountant", "Financial Analyst", "Finance Manager"],
    "Human Resources": ["HR Specialist", "Recruiter", "HR Manager"],
    "Marketing": ["Marketing Specialist", "Marketing Manager"],
    "Operations": ["Operations Analyst", "Operations Manager"],
    "Product": ["Product Designer", "Product Manager"],
    "Sales": ["Sales Representative", "Account Executive", "Sales Manager"],
}

JOB_TITLES = [title for titles in DEPARTMENT_TITLES.values() for title in titles]

# A yearly salary outside this range is almost always a typing slip or the wrong currency.
MIN_SALARY_USD = 1_000
MAX_SALARY_USD = 2_000_000


def to_usd(salary: int, currency: str) -> int:
    return int((salary * USD_RATES[currency]).quantize(Decimal(1), ROUND_HALF_UP))
