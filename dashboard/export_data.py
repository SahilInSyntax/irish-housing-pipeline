# Run once on your own computer, after notebooks 00-04, to export the tables the dashboard needs.
# Usage (from the 03_Code folder):  python dashboard/export_data.py
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

url = URL.create("postgresql+psycopg2", username=os.getenv("PG_USER", "postgres"),
                 password=os.getenv("PG_PASSWORD", "12345"), host=os.getenv("PG_HOST", "localhost"),
                 port=int(os.getenv("PG_PORT", "5433")), database="housing")
engine = create_engine(url)
out = Path(__file__).parent / "data"
out.mkdir(exist_ok=True)

# the same queries as the dashboard in notebook 04
queries = {
    "team_county_year": "SELECT * FROM team_county_year",
    "hpm09_monthly": "SELECT month_date, region, property_type, rppi::float AS rppi FROM hpm09_monthly",
    "rih02_county_halfyear": "SELECT county, period, year, half, monthly_rent_eur::float AS rent FROM rih02_county_halfyear",
    "ndq09_county_quarter": "SELECT county, year, quarter, completions FROM ndq09_county_quarter",
}
for name, sql in queries.items():
    df = pd.read_sql(sql, engine)
    df.to_csv(out / f"{name}.csv", index=False)
    print(f"{name}: {len(df):,} rows")
