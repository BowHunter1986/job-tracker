# Job tracker

A phone-first job tracking app for a small concrete and building contractor.

- **Jobs:** price, dates, status, amount collected, and what is left after costs
- **Hours:** one form logs the whole crew for a day; weekly totals by person
- **Costs:** sorted by QuickBooks category, with estimate next to actual
- **Extras:** track customer approval and billing for work added to a job
- **Export:** CSV files for jobs, hours, costs and extras

See [PLAN.md](PLAN.md) for the plan, ideas and how to work on the code.

## How it is built

One file, `index.html`, with no build step. It runs as a Claude artifact and saves through the artifact's `db` capability. Opened anywhere else, it shows a sign-in message because there is no database behind it.

No customer, job or pay records belong in this repository. Real data lives only in the app's private database.

| Collection | Holds |
|---|---|
| `jobs` | Name, customer, status, dates, price, collected, estimate by category |
| `people` | Name and hourly cost |
| `hours` | Job, day, person, hours, and the hourly cost at the time |
| `costs` | Job, date, category, amount, whether the bill is in |
| `extras` | Job, description, price, approval status |

## Test

```
pip install playwright && playwright install chromium
python3 tests/test_app.py
```
