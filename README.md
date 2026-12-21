# VENTURAX AI

## Run locally

```powershell
pip install -r requirements.txt
uvicorn main:app --reload
```

Open `http://localhost:8000`. The Jaipur evidence endpoint reads the bundled CSV files; Snowflake is not required for this report.

## Jaipur evidence

- `data/jaipur_business_cost_data.csv` contains the normalized evidence rows displayed by the dashboard.
- `data/jaipur_business_costs.csv` retains the detailed research records.
- `data/jaipur_sources.csv` contains the source catalog.
- `GET /jaipur-evidence` returns all Jaipur rows; add `business_type=cafe` or another supported category to filter.
- Missing customer-count, average-bill, and gross-margin metrics stay unavailable. The dashboard does not calculate financial forecasts, health scores, or business rankings from unsupported values.
- Rent records are asking-price listings, not completed leases. Job postings are not verified payroll. The PLOS ONE sales observation is broad retail, not niche-specific.

The CSV contents and citations were supplied for this project; check source pages before relying on them. Do not treat Perplexity or any source-backed estimate as observed business performance.

## Optional services

The Snowflake scripts support other endpoints. For a fresh database, run `snowflake_setup.sql` and then `snowflake_actuals_migration.sql`. **Do not rerun `snowflake_setup.sql` on an existing database:** it contains `CREATE OR REPLACE` statements.

Set `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, and optionally `SNOWFLAKE_WAREHOUSE`. `GEMINI_API_KEY`, `GOOGLE_PLACES_API_KEY`, `MAPPLS_CLIENT_ID`, and `MAPPLS_CLIENT_SECRET` are optional.

`/analyze` refuses to return financial projections unless its required benchmark, cost, and dynamics sources are marked `OBSERVED`. The actual-results write endpoint remains disabled unless the operator sets `ACTUAL_DATA_SUBMISSIONS_ENABLED=true`. It stores consented, user-reported actuals only; it does not store estimates, compare against forecasts, or feed forecast generation. Enable submissions only after reviewing the data-handling and privacy requirements.

## Live data limitations

- Nearby mapped businesses use OpenStreetMap Nominatim/Overpass; coverage is incomplete and is not a full business census.
- Weather uses Open-Meteo. PIN lookup uses the India Post PIN API. Local headlines use Google News India RSS, and holiday dates use the public Indian Holidays ICS feed.
- These live services can fail or return incomplete results. The dashboard does not substitute invented financial metrics when they are unavailable.
