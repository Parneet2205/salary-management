# Requirements: ACME Salary Management

## Goal

ACME pays 10,000 employees in several countries and tracks it all in Excel. Replace the
spreadsheet with a web app that does two jobs well:

1. **Keep records right.** Find, add, correct and remove an employee's salary record without
   breaking someone else's row.
2. **Answer pay questions.** "What is the median salary in Germany?" should take seconds, not a
   pivot table.

## User

**The HR Manager of ACME.** Knows pay and people, not SQL. Works on one record at a time, but is
asked about the whole company by finance and leadership. Today's pains: duplicate and inconsistent
labels ("Eng" / "Engineering"), salaries in different currencies that cannot be compared, and
formulas that break without anyone noticing.

## In scope

| Area | What the HR Manager gets |
|---|---|
| Records | Create, edit and delete an employee: name, email, country, department, job title, annual salary |
| Clean data | Country, department and job title come from fixed lists. Emails are unique. Currency follows from the country. Salaries outside a plausible range are rejected |
| Find | Search by name or email; filter by country, department, job title and salary range; sort by name, group or US dollars; server-side pages |
| Compare | Every salary is shown in local currency and in US dollars at a fixed planning rate |
| Insights | Headcount, median, average, minimum, maximum and total payroll; breakdown by country, department or job title; salary bands; top and bottom earners |
| Ask about pay | Plain-English questions answered from the database. Shows how the question was read. Says so when it does not understand instead of guessing |

**Done means:** any list page or insight over 10,000 rows returns in well under 200 ms on a laptop,
and every insight can be traced to rows in the table.

## Out of scope, and why

| Left out | Why |
|---|---|
| Payroll runs, payslips, tax and filings | A regulated product per country. This tool records what people are paid; it does not pay them |
| Login, SSO, roles | Needs ACME's identity provider. **Must be added before real salaries are loaded**; the demo uses generated people only |
| Approval workflows, salary history, audit log | Valuable, but they depend on ACME's process. First candidates for the next version |
| Bonus, equity, benefits | "Pay" here means annual base salary, so comparisons stay like for like |
| Excel import | The first real rollout needs it, but the column mapping depends on ACME's actual file. The seed script stands in for it |
| Live exchange rates | See trade-offs |
| Editing the lists of countries, departments and titles in the UI | They change rarely. They live in one file, `app/reference.py` |

## Key trade-offs

| Decision | Gain | Cost |
|---|---|---|
| Fixed planning exchange rates | A country's figures move when pay changes, not when the currency market does | USD figures are approximate, and labelled that way |
| Fixed lists instead of free text | Analytics group correctly from day one | A new job title needs a small code change |
| Currency derived from country | Impossible to save a rupee salary as dollars | No support for someone paid in a foreign currency |
| Median is the headline number, not average | A few very high salaries do not distort "typical" pay | Slightly harder to compute in SQLite |
| Question parser made of rules, LLM optional | Same question, same answer; free; works offline; no pay data leaves the server | Understands a fixed range of questions. An optional LLM only translates wording, it never produces a number |
| SQLite, one service | Runs anywhere in minutes; ample for one HR team and 10,000 rows | One writer at a time. Move to Postgres for several instances |
