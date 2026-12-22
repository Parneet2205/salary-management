"""Turn a pay question into a QueryPlan with rules only.

Every phrase that is recognised is removed from the text. If any meaningful word is left at the
end, the question is refused: answering "average salary in France" with the company-wide average
would be worse than no answer.
"""

import re
from collections.abc import Iterable

from app.reference import COUNTRY_CURRENCY, DEPARTMENT_TITLES, JOB_TITLES
from app.schemas.analytics import Dimension
from app.schemas.ask import Measure, QueryPlan
from app.schemas.employee import AMOUNT_LIMIT, EmployeeFilters

DEFAULT_EARNERS = 5
MAX_LIMIT = 50
SMALLEST_SALARY_IN_QUESTION = 1_000  # "over 500" is more likely a headcount than a salary

VALUES: dict[Dimension, Iterable[str]] = {
    "country": COUNTRY_CURRENCY,
    "department": DEPARTMENT_TITLES,
    "job_title": JOB_TITLES,
}
ALIASES: dict[Dimension, dict[str, str]] = {
    "country": {
        "us": "United States",
        "usa": "United States",
        "u s": "United States",
        "u s a": "United States",
        "america": "United States",
        "uk": "United Kingdom",
        "u k": "United Kingdom",
        "britain": "United Kingdom",
        "holland": "Netherlands",
    },
    "department": {
        "hr": "Human Resources",
        "support": "Customer Support",
        "engineer": "Engineering",
    },
    "job_title": {
        "director": "Director of Engineering",
        "directors of engineering": "Director of Engineering",
        "designer": "Product Designer",
        "senior engineer": "Senior Software Engineer",
        "senior developer": "Senior Software Engineer",
        "software developer": "Software Engineer",
        "sales rep": "Sales Representative",
    },
}
# Longest first, so "Senior Software Engineer" is not read as "Software Engineer".
PHRASES = sorted(
    (
        (phrase, dimension, value)
        for dimension, values in VALUES.items()
        for phrase, value in [*((v.lower(), v) for v in values), *ALIASES[dimension].items()]
    ),
    key=lambda entry: -len(entry[0]),
)

DIMENSION_WORDS: dict[Dimension, str] = {
    "country": r"countr(?:y|ies)|locations?",
    "department": r"departments?|depts?|teams?",
    "job_title": r"job titles?|titles?|roles?|jobs?|positions?",
}
MEASURE_WORDS: dict[Measure, str] = {
    "headcount": r"headcounts?|how many|number of",
    "median": r"medians?|typical(?:ly)?",
    "average": r"averages?|avg|mean",
    "total": r"totals?|payroll|costs?|spend(?:ing)?|sum",
    "minimum": r"minimum|min",
    "maximum": r"maximum|max",
}
HIGHEST = r"highest|most|top|best|largest|biggest"
LOWEST = r"lowest|least|fewest|bottom|worst|smallest"
BANDS = r"(?:(?:salary|pay) )?bands?|distribution|distributed"
PAY_WORDS = r"salary|salaries|pay|pays|paid|earns?|compensation|wages?"
PEOPLE_QUESTION = (
    rf"who|earners?|paid (?:employees?|people|person|staff)|(?:{HIGHEST}|{LOWEST}) paid"
)
NUMBER_WORDS = {
    word: number
    for number, word in enumerate("one two three four five six seven eight nine ten".split(), 1)
}

FILLER = set(
    """
    a an the of in for to at on by per each every across between and or vs versus with from as is
    are was be do does did have has what whats which who how much i me my we our you it its there
    their all any whole entire overall company acme organisation organization please show list give
    tell find get see compare comparison salary salaries pay pays paid paying earn earns earning
    earned earner earners make makes compensation wage wages employee employees people person staff
    worker workers someone everyone year yearly annual annually base range usd dollars
    """.split()
)

AMOUNT = (
    r"\$?(\d[\d,]*+(?:\.\d+)?)\s?(k|m|thousand|million)?\b"
    r"(?!\s*(?:employees|people|staff|%|percent))"
)
MULTIPLIERS = {None: 1, "k": 1_000, "thousand": 1_000, "m": 1_000_000, "million": 1_000_000}


class QuestionNotUnderstoodError(Exception):
    """The message is shown to the HR Manager."""


def parse_question(question: str) -> QueryPlan:
    minimum, maximum, text = _take_salary_limits(question.lower())
    limit, text = _take_limit(_normalise(text))
    selected, text = _take_values(text)
    group_by, text = _take_group(text, selected)
    phrasing = text  # the steps below remove words that the wording checks still need
    measures, text = _take_measures(text)
    wants_bands, text = _take(BANDS, text)
    lowest, text = _take(LOWEST, text)
    highest, text = _take(HIGHEST, text)

    if unknown := [word for word in text.split() if word not in FILLER]:
        raise QuestionNotUnderstoodError(f"I did not understand: “{' '.join(unknown)}”.")
    if lowest and highest:
        raise QuestionNotUnderstoodError("Ask for the highest or the lowest, one at a time.")

    filters = EmployeeFilters(**selected, min_salary_usd=minimum, max_salary_usd=maximum)
    order = "lowest" if lowest else "highest"
    ranked = lowest or highest or limit is not None
    has_limits = minimum is not None or maximum is not None

    if wants_bands:
        _refuse_group(group_by, "salary bands in India")
        return QueryPlan(intent="bands", filters=filters)

    names_people = _has("who|earners?|employees?|people", phrasing)
    if not measures and (ranked or has_limits) and _has(PEOPLE_QUESTION, phrasing):
        if names_people:
            _refuse_group(group_by, "top 5 earners in Germany")
        if not group_by:
            return QueryPlan(
                intent="earners", order=order, limit=limit or DEFAULT_EARNERS, filters=filters
            )
    if not measures and limit and not group_by:  # "top 5 salaries in Germany"
        return QueryPlan(intent="earners", order=order, limit=limit, filters=filters)

    if not measures and ranked and (not group_by or _asks_for_extreme_per_group(phrasing)):
        measures = ["minimum" if lowest else "maximum"]
    if not (measures or group_by or any(selected.values()) or _has(PAY_WORDS, phrasing)):
        raise QuestionNotUnderstoodError("That does not look like a question about pay.")
    return QueryPlan(
        intent="figures",
        # Naming two measures ("average and median") means show them all, which is what None does.
        measure=measures[0] if len(measures) == 1 else None,
        group_by=group_by,
        order=order,
        limit=limit,
        filters=filters,
    )


def _normalise(text: str) -> str:
    text = re.sub(r"['’]s\b|(?<=\d),(?=\d)", "", text)
    text = " ".join(re.sub(r"[^\w$€£₹¥%]", " ", text).split())
    # Phrases whose words would otherwise be read as a country or a department.
    return re.sub(r"\b(?:give|show|tell) us\b|\bus dollars\b|\b(?:salary|pay) data\b", " ", text)


def _has(pattern: str, text: str) -> bool:
    return re.search(rf"\b(?:{pattern})\b", text) is not None


def _take(pattern: str, text: str) -> tuple[bool, str]:
    """Remove every match of the pattern. Return whether there was one, and the rest."""
    rest, count = re.subn(rf"\b(?:{pattern})\b", " ", text)
    return count > 0, " ".join(rest.split())


def _take_salary_limits(text: str) -> tuple[int | None, int | None, str]:
    if match := re.search(rf"\bbetween {AMOUNT} and {AMOUNT}", text):
        low, high = sorted((_to_amount(match[1], match[2]), _to_amount(match[3], match[4])))
        if low >= SMALLEST_SALARY_IN_QUESTION:
            return low, high, text.replace(match[0], " ")
    minimum, text = _take_salary_limit("over|above|more than|at least", text)
    maximum, text = _take_salary_limit("under|below|less than|at most|up to", text)
    return minimum, maximum, text


def _take_salary_limit(words: str, text: str) -> tuple[int | None, str]:
    match = re.search(rf"\b(?:{words}) {AMOUNT}", text)
    if not match or _to_amount(match[1], match[2]) < SMALLEST_SALARY_IN_QUESTION:
        return None, text
    return _to_amount(match[1], match[2]), text.replace(match[0], " ")


def _to_amount(digits: str, unit: str | None) -> int:
    return int(min(float(digits.replace(",", "")) * MULTIPLIERS[unit], AMOUNT_LIMIT))


def _take_limit(text: str) -> tuple[int | None, str]:
    number = rf"(\d+|{'|'.join(NUMBER_WORDS)})"
    ranking = rf"({HIGHEST}|{LOWEST})"
    match = re.search(rf"\b(?:{ranking} {number}|{number} {ranking})\b", text)
    if not match:
        return None, text
    word = match[2] or match[3]
    limit = NUMBER_WORDS.get(word) or int(word)
    if not 1 <= limit <= MAX_LIMIT:
        raise QuestionNotUnderstoodError(f"I can list from 1 to {MAX_LIMIT} at a time.")
    return limit, text.replace(match[0], match[1] or match[4])


def _take_values(text: str) -> tuple[dict[Dimension, list[str]], str]:
    selected: dict[Dimension, list[str]] = {"country": [], "department": [], "job_title": []}
    for phrase, dimension, value in PHRASES:
        # "Engineering department" names one department; it does not ask to compare departments.
        found, text = _take(rf"{phrase}s?(?: (?:{DIMENSION_WORDS[dimension]}))?", text)
        if found and value not in selected[dimension]:
            selected[dimension].append(value)
    return selected, text


def _take_group(text: str, selected: dict[Dimension, list[str]]) -> tuple[Dimension | None, str]:
    groups: list[Dimension] = []
    for dimension, words in DIMENSION_WORDS.items():
        found, text = _take(words, text)
        if found:
            groups.append(dimension)
    # "Compare India and Germany" asks for one line per country.
    groups = groups or [dimension for dimension, values in selected.items() if len(values) > 1]
    if len(groups) > 1:
        raise QuestionNotUnderstoodError(
            "I can compare by country, department or job title, one at a time."
        )
    return (groups[0] if groups else None), text


def _take_measures(text: str) -> tuple[list[Measure], str]:
    measures: list[Measure] = []
    if _has("(?:most|fewest|least) (?:employees|people|staff)", text):
        measures.append("headcount")
    for measure, words in MEASURE_WORDS.items():
        found, text = _take(words, text)
        if found and measure not in measures:
            measures.append(measure)
    return measures, text


def _asks_for_extreme_per_group(phrasing: str) -> bool:
    """True for "highest salary in each country", false for "highest paying country"."""
    return _has(f"(?:{HIGHEST}|{LOWEST}) salary", phrasing) and _has("by|per|each|every", phrasing)


def _refuse_group(group_by: Dimension | None, example: str) -> None:
    if group_by:
        raise QuestionNotUnderstoodError(
            f"I can answer that for one group at a time, for example: {example}."
        )
