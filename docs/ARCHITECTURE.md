# Architecture

One FastAPI service answers the API and serves the built React app. One SQLite file holds the data.

```mermaid
flowchart LR
    HR([HR Manager]) --> UI

    subgraph Browser
        UI[React app<br/>Employees · Insights · Ask about pay]
    end

    subgraph Service[Single container]
        API[routers<br/>HTTP, status codes]
        EMP[services/employees<br/>CRUD, filters, paging]
        ANA[services/analytics<br/>stats, breakdowns, bands]
        ASK[services/ask<br/>question → plan → answer]
        ORM[models<br/>SQLAlchemy]
        STATIC[Built frontend]
    end

    DB[(SQLite)]
    LLM[[Claude API<br/>optional]]
    SEED[scripts/seed.py<br/>10,000 employees]

    UI -->|/api JSON| API
    UI -->|HTML, JS| STATIC
    API --> EMP & ANA & ASK
    ASK --> ANA & EMP
    ASK -.->|question text only,<br/>when the rules cannot read it| LLM
    EMP & ANA --> ORM --> DB
    SEED -->|first boot| DB
```

## Layers

| Folder | Responsibility | Does not |
|---|---|---|
| `app/routers` | Parse the request, call one service, choose the status code | Build queries |
| `app/services` | All queries and rules | Know about HTTP |
| `app/schemas` | What a valid request and response look like | Touch the database |
| `app/models` | The table and its indexes | Contain logic |
| `app/reference.py` | Countries, currencies, planning rates, departments and titles | |

The filters (`country`, `department`, `job_title`, salary range, search) are one function. The
table, the insights and the question panel all use it, so they cannot disagree about who is counted.

## Data model

One table, `employees`:

| Column | Type | Notes |
|---|---|---|
| `id` | integer | primary key |
| `full_name` | text | |
| `email` | text | unique, stored in lower case |
| `country`, `department`, `job_title` | text | validated against `app/reference.py` |
| `currency` | text | set by the server from the country |
| `salary` | integer | annual base salary, whole units of the local currency |
| `salary_usd` | integer | set by the server: `salary × planning rate`, rounded |

**Why whole numbers.** Annual base salaries are agreed in whole units, and integers add up exactly.

**Why store `salary_usd`.** Sorting, filtering and ranking across currencies need one comparable
column, and only a stored column can be indexed. The cost: changing a planning rate means updating
the stored values for that currency.

**Why one table.** Countries, departments and titles have no attributes of their own yet that ACME
edits. Lookup tables would add joins to every query without adding information.

## Indexes

| Index | Serves |
|---|---|
| `(country, salary_usd)` | filter by country; the highest or lowest paid in a country |
| `(department, salary_usd)` | the same for departments |
| `(job_title, salary_usd)` | the same for job titles |
| `(salary_usd)` | salary range filter, sort by salary, top and bottom earners |
| `(full_name)` | the default order of the table |
| `(email)` unique | no duplicate people |

The first three lead with the filter column, so they work as plain indexes on country, department
and job title. Adding `salary_usd` means "highest paid in India" reads the first rows of the index
instead of sorting everyone in India. `EXPLAIN QUERY PLAN` confirms each index is used for the
purpose above. Medians still sort inside the query, because ties in dollars are settled by the
local salary.

## Performance with 10,000 rows

- **Paging happens in SQL** (`LIMIT` / `OFFSET`), at most 100 rows a page. Deep offsets are cheap at
  this size; keyset paging is the next step at millions of rows.
- **Statistics are computed in SQL.** SQLite has no `MEDIAN`, so a window function numbers each
  group's salaries and the middle one or two are averaged. One query returns every figure for every
  group.
- **Search is a substring match** and cannot use an index. Scanning 10,000 short strings takes a few
  milliseconds. At 100 times the size this becomes SQLite FTS5 or Postgres trigram search.
- **Seeding is one transaction** with one bulk insert, well under a second.

Measured over HTTP on a laptop with the seeded 10,000 rows, middle value of five requests. The target
in the requirements was 200 ms.

| Request | Time |
|---|---|
| First page of the table | 11 ms |
| Page 400, sorted by salary | 17 ms |
| Search by name | 27 ms |
| Summary | 44 ms |
| Breakdown by country / job title | 46 / 50 ms |
| Salary bands | 5 ms |

## Ask about pay

```mermaid
flowchart LR
    Q[Question] --> R{Rules understand<br/>every word?}
    R -->|yes| P[Plan: measure, grouping, filters]
    R -->|no| K{LLM configured?}
    K -->|yes| L[LLM fills in the same plan] --> P
    K -->|no| H[Say which words were not understood<br/>and suggest questions]
    P --> S[Existing services run the query] --> A[Answer + how it was read]
```

The important rule: **if a meaningful word is not recognised, the panel does not answer.** "Average
salary in France" must not quietly return the average for the whole company. The LLM can only fill in
the plan, which is validated like any other input. Every number comes from SQL.

## Trade-offs and what comes next

| Now | Limit | Next step |
|---|---|---|
| No authentication | Anyone with the URL can read and edit | SSO in front of the service, before any real data |
| Tables created at start-up | No schema history | Alembic with the first schema change |
| Last save wins | Two people editing one record overwrite each other | A version column and a conflict message |
| Planning rates in code | Changing one means a release and a data update | A rates table with effective dates |
| SQLite on one disk | One instance only | Postgres: install its driver and set `DATABASE_URL` |
