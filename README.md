# ACME Salary Management

A web app for ACME's HR Manager to manage the salaries of 10,000 employees in 10 countries, and to
answer questions about how the company pays people. It replaces a spreadsheet.

**Live app:** <https://acme-salaries-250e.onrender.com>. It sleeps when nobody uses it, so the first
visit can take a minute or two.

| Employees | Insights |
|---|---|
| ![Employee table filtered to Engineering in India](docs/images/employees.png) | ![Pay insights with an answered question](docs/images/insights.png) |

## What it does

- **Employees:** search, filter by country, department, job title and salary range, sort, and page
  through 10,000 records on the server. Add, edit and delete with validation.
- **Insights:** median, average, lowest, highest and total pay; breakdown by country, department or
  job title; salary bands; highest and lowest paid. Every figure can be filtered, and the breakdown
  and the bands link to the employees behind them.
- **Ask about pay:** type "Which country has the highest average salary?" and get the answer, the
  table and how the question was read. It needs no API key. If it does not understand a word, it says
  so instead of guessing.

Salaries are kept in local currency and compared in US dollars at fixed planning rates.

## Run it

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/) and Node 24.

```bash
uv sync                                                # Python packages
uv run python scripts/seed.py                          # 10,000 employees
(cd frontend && npm ci && npm run build)               # the web app
uv run uvicorn app.main:app                            # http://localhost:8000
```

The API documentation is at <http://localhost:8000/docs>.

**Without uv:** `python3 -m venv .venv && source .venv/bin/activate && pip install -e . --group dev`,
then leave out `uv run` in the commands here.

**Working on the frontend:** keep the API running, run `npm run dev` in `frontend/`, and open
<http://localhost:5173>. Changes appear without a build.

### Seed the 10,000 employees

```bash
uv run python scripts/seed.py            # does nothing if employees already exist
uv run python scripts/seed.py --reset    # deletes every employee, then adds the 10,000 again
```

The same people and salaries are generated every time.

### Run the tests

```bash
uv run pytest
```

The tests use an in-memory database and never call the network. The run fails below 90% coverage.

## Deploy

The `Dockerfile` builds the frontend, serves it from FastAPI, and seeds the database on first start.
One service, one URL.

> **There is no login.** Anyone with the URL can read and change the data, so deploy it with the
> generated employees only.

**Render** (free, reads `render.yaml`): in the dashboard choose **New > Blueprint**, select this
repository and apply.

> **Render's free plan suits demo data only.** The app sleeps after 15 minutes without visitors, and
> the next visit waits a minute or two. Every sleep, restart or deploy deletes the SQLite file, so
> edits are lost and the app starts again with the original 10,000 generated employees.

**Railway:** choose **New Project > Deploy from GitHub repo**. It finds the `Dockerfile` by itself.
Then open **Settings > Networking > Generate Domain**.

**Fly.io** (reads `fly.toml`):

```bash
fly launch --copy-config --ha=false --name <a-unique-name>
```

Keep `--ha=false`. The default is two machines, and each would have its own database.

**Any machine with Docker:**

```bash
docker build -t salary-management .
docker run -p 8000:8000 -v salary-data:/data salary-management
```

**To keep edits**, attach a volume at `/data`. On Render this needs a paid plan. Railway and Fly.io
also lose edits on a restart without a volume. Railway mounts volumes as root, so set
`RAILWAY_RUN_UID=0` there too.

### Settings

All are optional environment variables.

| Name | Default | Purpose |
|---|---|---|
| `PORT` | `8000` | Port inside the container. Most hosts set it |
| `DATABASE_URL` | `sqlite:///./salary.db`, or `/data/salary.db` in the container | Where the data is |
| `ANTHROPIC_API_KEY` | not set | Lets Claude read questions the built-in rules cannot |
| `ANTHROPIC_MODEL` | `claude-opus-5-5` | Which model reads them |

With a key set, Claude receives the text of the question and the lists of countries, departments and
job titles. It never receives salaries or employee records, and it only chooses what to look up:
every number comes from the database. On a public URL, visitors' questions spend your API credit.

## How it is built

| | |
|---|---|
| `app/` | FastAPI: `routers` → `services` → `models`, with `schemas` for validation |
| `scripts/seed.py` | The 10,000 employees |
| `frontend/` | React, TypeScript, Vite, Tailwind, shadcn/ui, Recharts |
| `tests/` | Unit and API tests |

- [Requirements](docs/REQUIREMENTS.md): who it is for, what is in and out, and why
- [Architecture](docs/ARCHITECTURE.md): diagram, schema, indexes, performance, trade-offs
- [AI usage](docs/AI_USAGE.md): the instructions given to the AI and how its output was checked
