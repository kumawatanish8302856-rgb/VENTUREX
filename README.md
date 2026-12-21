# VENTURAX AI

**A data-backed business planning assistant for small and aspiring retailers.**

VENTURAX helps a user explore whether a small business idea may fit a chosen city, locality, and budget. It brings business assumptions, setup and operating costs, seasonal context, and planning calculations into one dashboard. The goal is to make early planning easier—not to promise that a business will succeed.

## What problem does it address?

Someone planning a neighbourhood business often has to piece together costs, local context, and business assumptions from different places. VENTURAX puts those inputs into a guided workflow and makes the assumptions visible so the user can explore scenarios before investing.

## What can a user do?

The dashboard offers three planning modes:

- **Mode A — Evaluate an idea:** choose a business type and location, enter planning assumptions (including actual rent if known), and review a full analysis, three scenarios, and an action plan.
- **Mode B — Explore ideas:** enter a budget and compare business suggestions that fit within it.
- **Mode C — Improve an existing shop:** describe the shop and its main challenge to get a health check and a 30-day plan.

The main workflow is **Mode → Location → Business → Assumptions → Dashboard**. The dashboard can also show locality signals, mapped nearby places, weather and seasonal context, loan-planning estimates, and commercial shop listings.

## How Snowflake is used

Snowflake is the app's optional cloud data store and SQL query layer. The setup script creates the `VENTURAX.MAIN` database/schema and tables for:

| Table | What it stores |
| --- | --- |
| `MARKET_DATA` | City- and business-type planning assumptions |
| `LOCALITY_DATA` | Locality-level assumptions and explanatory notes |
| `COST_DATA` | Setup, licensing, staffing, and other cost estimates |
| `COMPETITORS` | Local competitor estimates and their stated sources |
| `NICHE_DYNAMICS` | Seasonality, ramp-up, working-day, and aggregator assumptions |
| `CAPEX_BREAKDOWN` | Itemized setup-cost estimates |
| `SAVED_REPORTS` | Analysis inputs and results as semi-structured `VARIANT` data |
| `SHOP_LISTINGS` | Owner-created commercial rent/sale listings |

When credentials are configured, the FastAPI backend uses the Snowflake Python Connector to query the relevant city, locality, and business-type data. It combines matching market, cost, seasonality, and setup-cost records, then returns the inputs to the app's calculation and dashboard flow. The backend also has paths to save analysis reports and to create, list, and deactivate owner-created shop listings.

This makes the project a practical example of connecting an application to Snowflake for structured storage, SQL querying, and app-facing data. It does **not** currently use Snowpark, Snowflake Cortex, or a Snowflake-hosted machine-learning model.

### Demo data versus connected Snowflake

You can run the dashboard without Snowflake credentials. In that case, the frontend keeps its built-in demo assumptions; backend data-dependent features may be unavailable, and shop listings use a local fallback. Configuring Snowflake is necessary to demonstrate the Snowflake-backed query and storage paths.

The SQL setup includes seeded and illustrative planning data. Some locality records include source descriptions, but the figures are not a live, comprehensive, independently verified market feed. Connecting Snowflake stores and serves the values; it does not make estimates more authoritative.

## How the application fits together

1. **Frontend — `index.html`:** renders the dashboard, gathers user inputs, and calls the backend. It can also be opened directly for a frontend-only preview.
2. **API and calculations — `main.py`:** FastAPI serves the dashboard and endpoints for analysis, locality information, weather, PIN lookup, news, holiday/seasonality context, and shop listings. It applies the planning calculations and returns results to the frontend.
3. **Data — Snowflake or demo/fallback data:** Snowflake is used when configured. Without it, the dashboard can still present its built-in estimates; some backend features have local or demo fallbacks.
4. **Optional integrations:** Gemini can provide text explanations when `GEMINI_API_KEY` is configured. Public services provide selected map, weather, PIN, news, and calendar information; optional provider keys can enable additional integrations.

## Run locally on Windows

### Requirements

- Python 3.10 or later
- Internet access for package installation and public data services
- Snowflake account and credentials only if you want to use the Snowflake-backed paths

Open PowerShell in the project folder and run:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Then open:

- Dashboard: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- API health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- Interactive API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

The `127.0.0.1` host makes the server available on the local computer. `--reload` is intended for development. Stop the server with `Ctrl+C` in PowerShell.

For a frontend-only preview, open `index.html` directly in a browser. Backend-powered features require the local server.

## Connect Snowflake (optional)

1. In a Snowflake worksheet, run [`snowflake_setup.sql`](./snowflake_setup.sql) to create the database, schema, tables, and demo seed data.
2. Create a `.env` file in the project folder:

   ```text
   SNOWFLAKE_ACCOUNT=your_account
   SNOWFLAKE_USER=your_user
   SNOWFLAKE_PASSWORD=your_password
   SNOWFLAKE_WAREHOUSE=your_warehouse
   ```

   `SNOWFLAKE_WAREHOUSE` is optional; the backend defaults to `COMPUTE_WH`.
3. Restart the backend so it loads the credentials.

Do not commit `.env` or expose credentials in screenshots, logs, or source code. The setup script uses `CREATE OR REPLACE` for several seeded tables; rerunning it can replace their existing contents.

Optional integrations can also be configured in `.env` or the process environment:

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Enables Gemini-generated explanations |
| `GEMINI_MODEL` | Selects the Gemini model; optional |
| `GOOGLE_PLACES_API_KEY` | Optional Places integration |
| `MAPPLS_CLIENT_ID`, `MAPPLS_CLIENT_SECRET` | Optional Mappls integration |

## Data sources and important limitations

- Nearby mapped businesses and locality lookup use public [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/) and [Overpass](https://overpass-api.de/) services. The map searches a 2 km radius (up to 100 matching mapped places); footfall anchors check 1.5 km. OSM coverage is incomplete, so mapped results are not a complete business census or verified competitor count. Keep the visible OpenStreetMap attribution and follow the services' usage policies.
- Weather and the 7-day outlook use [Open-Meteo](https://open-meteo.com/). Six-digit PIN lookup uses the public India Post PIN API; local headlines use Google News India RSS; holiday dates use Google Calendar's public India Holidays ICS feed, combined with seasonal retail windows.
- Jaipur locality suggestions are examples. Users can enter another locality or PIN code, but this does not mean verified data is available for every location.
- No connected locality-level feed currently verifies demographics, rent, footfall, ticket size, or margins. Mode A lets users enter actual rent; other niche-specific inputs remain editable estimates until verified data is supplied. Mapped business counts are not used as a demand estimate.
- Scheme eligibility and the MUDRA/PMEGP loan EMI simulator are planning aids, not official bank sanction or subsidy guarantees.

Treat outputs as **planning guidance**. Verify local costs, demand, competition, legal requirements, and financing details independently before making an investment.
