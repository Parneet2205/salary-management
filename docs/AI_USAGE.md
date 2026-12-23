# How I used AI

I used [Claude Code](https://claude.com/claude-code) to build this project. Claude wrote the code,
the tests and the documents from my instructions, and the commits carry a `Co-Authored-By` line for
it. This page covers what I asked for, how the result was checked, what turned out to be wrong and
what is still untested.

## How I guided it

I gave Claude one detailed brief. Shortened, it said:

> Build web-based salary management for ACME, 10,000 employees in several countries, now in Excel.
> The user is the HR Manager, who must be able to manage salary records and quickly answer questions
> about how the organisation pays people.
>
> 1. Write `docs/REQUIREMENTS.md` **before any code**: goal, persona, scope, what is left out and
>    why, trade-offs.
> 2. Backend: FastAPI, SQLite, SQLAlchemy, Pydantic, split into models, schemas, services and
>    routers. Index country, department, job title and salary.
> 3. A fast, deterministic, idempotent seed script for 10,000 realistic employees.
> 4. Frontend: React with a component library. Server-side paging, search and filters; create, edit
>    and delete with validation; an analytics dashboard; an "Ask about pay" panel that works without
>    an API key, with an optional LLM.
> 5. A meaningful, fast, deterministic pytest suite.
> 6. One Dockerfile that serves everything and seeds itself on first boot.
> 7. Commit step by step so the history shows how the solution evolved.

I also have a few rules that Claude follows in all my projects. Make the smallest change that fully
solves the problem. Do not add features I did not ask for. Reproduce a bug with a failing test before
fixing it. Validate every input, and keep secrets out of the code.

## How the output was checked

My brief asked Claude to confirm that the tests pass and that the app runs end to end. Claude ran
these checks:

| Check | Result |
|---|---|
| `pytest` and `ruff` | 155 tests pass, 99% coverage, no lint errors |
| Sixteen bugs put into the code on purpose, one at a time, to test the tests | 15 caught. The other one changes nothing a user could see |
| About 45 questions typed into the question reader, including traps such as "salary in France" and "everyone excluding India" | Valid ones read correctly, traps refused |
| A Playwright run of 23 steps in a real browser, including a phone-sized window and a server failure | All pass |
| Screenshots of every screen | Showed layout faults that the browser run had passed |
| `EXPLAIN QUERY PLAN` and response times with 10,000 rows | Indexes used; every request at 50 ms or less on a laptop |
| The Docker image, built for the same processor type as Render and run with Render's port and the free plan's memory limit | Seeds 10,000 employees on first start, serves the app and the API, keeps edits after a restart |
| The live app on Render: 18 API checks (health, paging, filters, create, edit, delete, 409 and 422 errors, insights, "Ask about pay" with no API key), then the same 23 browser steps | All pass |

## What was wrong, and what changed

The first version had faults. The checks above found these, and each one was fixed:

| Fault | Found by |
|---|---|
| The salary bands endpoint failed on every request | Calling each endpoint |
| SQLite gave a new employee the id of one just deleted, so an old browser tab could edit the wrong person | Trying the endpoints before writing tests |
| No test would have noticed a wrong median across currencies, or an unstable order between pages | Putting bugs in on purpose |
| Loading the LLM library added over a second to every start, even without a key | Timing the start |
| On a phone, bars in the chart were squeezed out of proportion | Looking at screenshots, then measuring the bars |
| Pausing after the space in "priya sharma" searched for "priyasharma" and found nobody | Code review by Claude, then reproduced in a browser |
| The LLM could ask for salary bands "by country" and get an answer that ignored the country | Code review by Claude, then a failing test |
| A document said the indexes save sorting for medians. They do not | Reading the query plan |
| The container took 85 seconds to start on a tenth of a CPU, which is what Render's free plan gives. It now takes 43 | Running the image with that limit |

## Where I do not rely on AI

In the app, an LLM never produces a number. It can only fill in a query plan, which is validated like
any other input, and SQL does the rest. The "Ask about pay" panel works without one. If a question
contains a word the panel does not know, it says so and gives no answer.

## Not checked

- The LLM option was tested against a simulated API, not the live one. The live app has no API key.
- The browser steps were run during the build and are not part of the repository's tests.
