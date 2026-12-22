"""Fill an empty database with 10,000 generated employees.

    python scripts/seed.py            # does nothing if employees already exist
    python scripts/seed.py --reset    # deletes every employee first

The same employees are generated every time.
"""

import argparse
import random
import time
import unicodedata
from collections import Counter
from collections.abc import Sequence
from typing import Any, NamedTuple

from sqlalchemy import Engine, delete, insert, select

from app.database import Base, engine
from app.models import Employee
from app.reference import COUNTRY_CURRENCY, DEPARTMENT_TITLES, USD_RATES, to_usd

EMPLOYEE_COUNT = 10_000
RANDOM_SEED = 42
PAY_SPREAD = 0.14  # standard deviation of the log-normal noise around a title's typical pay

NAMES = {
    "english": (
        "Olivia Liam Emma Noah Ava James Sophia Lucas Grace Henry Chloe Jack Ella Oscar Lily "
        "Daniel Zoe Samuel Ruby Thomas Hannah George Megan Aaron Claire Adam Nora Ryan Alice "
        "Marcus Leah Owen Tessa Caleb Naomi Victor Julia Simon Paige Dylan",
        "Smith Johnson Williams Brown Taylor Davies Wilson Evans Walker Wright Thompson White "
        "Hughes Edwards Green Hall Wood Harris Lewis Martin Clarke Cooper Ward Turner Hill "
        "Morris Moore Baker Carter Mitchell Campbell Parker Collins Murphy Kelly Bennett Reed "
        "Foster Brooks Hayes",
    ),
    "indian": (
        "Aarav Priya Rohan Ananya Vikram Kavya Arjun Neha Rahul Isha Karan Meera Aditya Pooja "
        "Siddharth Divya Nikhil Shreya Varun Anjali Manish Ritu Suresh Lakshmi Amit Sneha "
        "Harpreet Farhan Tanvi Gaurav",
        "Sharma Patel Singh Kumar Reddy Iyer Gupta Nair Mehta Joshi Verma Rao Desai Kapoor "
        "Chopra Bose Menon Kulkarni Malhotra Banerjee Pillai Agarwal Khan Shetty Das Mishra "
        "Bhatt Saxena Gill Chatterjee",
    ),
    "german": (
        "Lukas Anna Felix Lena Jonas Marie Paul Clara Maximilian Laura Leon Sophie Niklas Jana "
        "Tobias Katharina Florian Miriam Jürgen Britta",
        "Müller Schmidt Schneider Fischer Weber Meyer Wagner Becker Schulz Hoffmann Koch Bauer "
        "Richter Klein Wolf Schröder Neumann Schwarz Zimmermann Krüger",
    ),
    "dutch": (
        "Daan Sanne Bram Lotte Sem Fleur Thijs Anouk Ruben Femke Jeroen Maaike Pieter Iris",
        "Jansen Visser Bakker Smit Meijer Mulder Bos Vos Peters Hendriks Dekker Dijkstra "
        "Kuipers Postma",
    ),
    "japanese": (
        "Haruto Yui Sota Aoi Ren Hina Kaito Sakura Takumi Misaki Daiki Nanami Kenji Emi Hiroshi "
        "Yuna",
        "Sato Suzuki Takahashi Tanaka Watanabe Ito Yamamoto Nakamura Kobayashi Kato Yoshida "
        "Yamada Sasaki Matsumoto Inoue Kimura",
    ),
    "brazilian": (
        "João Maria Pedro Ana Gabriel Beatriz Rafael Camila Thiago Larissa Bruno Fernanda "
        "Gustavo Juliana Felipe Letícia Rodrigo Mariana",
        "Silva Santos Oliveira Souza Lima Pereira Ferreira Costa Rodrigues Almeida Nascimento "
        "Carvalho Araújo Ribeiro Gomes Martins Rocha Barbosa",
    ),
    "singaporean": (
        "Wei Mei Jun Hui Kai Xin Aisyah Farid Siti Hakim Ravi Deepa Darren Rachel Jasmine Ethan "
        "Cheryl Desmond",
        "Tan Lim Lee Ng Ong Wong Goh Chua Chan Koh Teo Ang Yeo Tay Ho Sim Rahman Ismail",
    ),
}


class CountryProfile(NamedTuple):
    headcount_weight: int
    pay_level: float  # relative to the United States
    names: str


class TitleProfile(NamedTuple):
    headcount_weight: int
    us_pay: int


COUNTRIES = {
    "United States": CountryProfile(28, 1.00, "english"),
    "India": CountryProfile(24, 0.28, "indian"),
    "United Kingdom": CountryProfile(10, 0.74, "english"),
    "Germany": CountryProfile(9, 0.78, "german"),
    "Canada": CountryProfile(7, 0.80, "english"),
    "Brazil": CountryProfile(6, 0.33, "brazilian"),
    "Australia": CountryProfile(5, 0.82, "english"),
    "Japan": CountryProfile(4, 0.62, "japanese"),
    "Singapore": CountryProfile(4, 0.79, "singaporean"),
    "Netherlands": CountryProfile(3, 0.76, "dutch"),
}

TITLES = {
    "Support Specialist": TitleProfile(150, 52_000),
    "Support Manager": TitleProfile(15, 88_000),
    "Data Analyst": TitleProfile(40, 85_000),
    "Data Scientist": TitleProfile(30, 135_000),
    "Software Engineer": TitleProfile(170, 118_000),
    "Senior Software Engineer": TitleProfile(90, 158_000),
    "QA Engineer": TitleProfile(50, 92_000),
    "DevOps Engineer": TitleProfile(40, 132_000),
    "Engineering Manager": TitleProfile(28, 188_000),
    "Director of Engineering": TitleProfile(5, 245_000),
    "Accountant": TitleProfile(35, 76_000),
    "Financial Analyst": TitleProfile(25, 89_000),
    "Finance Manager": TitleProfile(10, 128_000),
    "HR Specialist": TitleProfile(28, 68_000),
    "Recruiter": TitleProfile(22, 71_000),
    "HR Manager": TitleProfile(8, 106_000),
    "Marketing Specialist": TitleProfile(45, 70_000),
    "Marketing Manager": TitleProfile(14, 112_000),
    "Operations Analyst": TitleProfile(60, 72_000),
    "Operations Manager": TitleProfile(18, 108_000),
    "Product Designer": TitleProfile(25, 115_000),
    "Product Manager": TitleProfile(27, 142_000),
    "Sales Representative": TitleProfile(80, 60_000),
    "Account Executive": TitleProfile(45, 96_000),
    "Sales Manager": TitleProfile(15, 136_000),
}

TITLE_DEPARTMENT = {
    title: department for department, titles in DEPARTMENT_TITLES.items() for title in titles
}


def round_to_three_digits(amount: float) -> int:
    """1,234,567 becomes 1,230,000: salaries are agreed in round numbers in every currency."""
    return int(round(amount, 3 - len(str(int(amount)))))


def email_for(full_name: str, times_seen: int) -> str:
    ascii_name = unicodedata.normalize("NFKD", full_name).encode("ascii", "ignore").decode()
    suffix = str(times_seen) if times_seen > 1 else ""
    return f"{ascii_name.lower().replace(' ', '.')}{suffix}@acme.example"


def generate_employees(count: int = EMPLOYEE_COUNT) -> list[dict[str, Any]]:
    rng = random.Random(RANDOM_SEED)
    countries = rng.choices(
        list(COUNTRIES), [profile.headcount_weight for profile in COUNTRIES.values()], k=count
    )
    titles = rng.choices(
        list(TITLES), [profile.headcount_weight for profile in TITLES.values()], k=count
    )
    name_pools = {key: (first.split(), last.split()) for key, (first, last) in NAMES.items()}
    seen: Counter[str] = Counter()
    rows = []
    for country, title in zip(countries, titles, strict=True):
        profile = COUNTRIES[country]
        first_names, last_names = name_pools[profile.names]
        full_name = f"{rng.choice(first_names)} {rng.choice(last_names)}"
        seen[full_name] += 1
        currency = COUNTRY_CURRENCY[country]
        pay_usd = TITLES[title].us_pay * profile.pay_level * rng.lognormvariate(0, PAY_SPREAD)
        salary = round_to_three_digits(pay_usd / float(USD_RATES[currency]))
        rows.append(
            {
                "full_name": full_name,
                "email": email_for(full_name, seen[full_name]),
                "country": country,
                "department": TITLE_DEPARTMENT[title],
                "job_title": title,
                "currency": currency,
                "salary": salary,
                "salary_usd": to_usd(salary, currency),
            }
        )
    return rows


def seed_database(target: Engine, reset: bool = False, count: int = EMPLOYEE_COUNT) -> int:
    """Return how many employees were added: 0 if the table already had any."""
    Base.metadata.create_all(target)
    with target.begin() as connection:
        if reset:
            connection.execute(delete(Employee))
        elif connection.scalar(select(Employee.id).limit(1)) is not None:
            return 0
        connection.execute(insert(Employee), generate_employees(count))
    return count


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reset", action="store_true", help="delete every employee first")
    args = parser.parse_args(argv)

    started = time.perf_counter()
    added = seed_database(engine, reset=args.reset)
    elapsed = time.perf_counter() - started
    if added:
        print(f"Added {added:,} employees in {elapsed:.2f}s")
    else:
        print("Employees already exist, nothing added. Use --reset to start again.")


if __name__ == "__main__":
    main()
