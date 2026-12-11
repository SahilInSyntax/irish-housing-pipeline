# Irish Housing Pipeline – code

**Research question:** Has new housing supply in Ireland kept pace with rising prices and rents since 2015, and do the places that built the most homes show slower growth?

## Contents

| File / folder | What it is |
|---|---|
| `00_Setup.ipynb` | Installs libraries, checks PostgreSQL and MongoDB, creates the database. **Run first.** |
| `01_Sahil_HPM09_Property_Prices.ipynb` | HPM09 property price index (JSON-stat): API → **MongoDB** (raw) → ETL → PostgreSQL |
| `02_Prathmesh_RIH02_Rents.ipynb` | RIH02 RTB rents (CSV, 674k rows): API → PostgreSQL raw table → ETL → PostgreSQL |
| `03_Shivam_NDQ09_Completions.ipynb` | NDQ09 new dwelling completions (CSV): API → PostgreSQL raw table → ETL → PostgreSQL |
| `04_Team_Analysis_and_Dashboard.ipynb` | Joins all three, runs the statistical tests, and builds the interactive Dash dashboard |
| `data/raw/` | Copies of the three CSO datasets, used if the API can't be reached |
| `outputs/` | Figures (PNG), summary tables, the dashboard's main-finding charts as interactive HTML, and a dashboard screenshot |
| `requirements.txt` | Python libraries |

Each notebook's header names the dataset owner and has a **Contributions** line for the team to complete.

```
CSO PxStat API ──JSON-stat──> MongoDB (raw) ─────┐
               ──CSV────────> PostgreSQL (raw) ──┼─> Python ETL ─> PostgreSQL (processed) ─> analysis, figures, dashboard
```

## How to run

1. Install **PostgreSQL** and **MongoDB** and make sure both are running. The notebooks expect PostgreSQL on port
   **5433** (PostgreSQL's default is 5432). If your server uses 5432, set the environment variable `PG_PORT=5432`
   or change `PG_PORT` in the **Settings and helpers** cell (see *Database settings* below). MongoDB uses its default port 27017.
2. Open this folder in VS Code or Jupyter.
3. Open **`00_Setup.ipynb`** and run the first code cell (`%pip install ...`). Restart the kernel, then run the rest of the notebook. All checks should say OK.
4. Run **01 → 02 → 03 → 04** in order (*Run All* in each).
5. The dashboard appears at the bottom of notebook 04. If it doesn't show inside VS Code, open http://127.0.0.1:8050 in a browser while notebook 04 is running.

### Order of execution

Notebooks **00 → 01 → 02 → 03 → 04** must be run in this order, on one machine, against the same PostgreSQL and
MongoDB servers. Each notebook reads tables written by the earlier ones, and notebook 04 reads only the processed
tables from 01–03.

### Tested with

| Software | Version |
|---|---|
| Python | 3.14 |
| PostgreSQL | 19 |
| MongoDB | 9.0 |

These are the versions reported in the outputs of `00_Setup.ipynb`.

## Database settings

Every notebook has a **Settings and helpers** cell near the top. The current values are:

| Setting | Value |
|---|---|
| PostgreSQL host / port | `localhost` / `5433` |
| PostgreSQL user / password | `postgres` / `12345` |
| PostgreSQL database | `housing` (created automatically) |
| MongoDB | `mongodb://localhost:27017`, database `housing_raw` (created automatically) |

If someone's setup differs, they change the values in that cell. Environment variables `PG_PASSWORD`, `PG_PORT`, `PG_HOST`, `PG_USER` and `MONGO_URI` also override them without editing the notebooks.
