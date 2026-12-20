# VENTURAX AI
Open `index.html` in a browser for the demo dashboard.

With backend + Snowflake:
1. Run `snowflake_setup.sql` in a Snowflake worksheet.
2. Run `pip install -r requirements.txt`
3. Set env: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, (optional) SNOWFLAKE_WAREHOUSE
4. Optional AI key: GEMINI_API_KEY
5. `uvicorn main:app --reload` then open http://localhost:8000
The dashboard identifies the financial data source returned by the backend.

## Data sources and limitations
- Nearby mapped businesses and locality lookup use the public [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/) and [Overpass](https://overpass-api.de/) services. The map searches a 2 km radius and displays up to 100 matching mapped places. OSM coverage is incomplete, so this is not a full business census or verified competitor count. Keep the visible OpenStreetMap attribution and follow the services' usage policies.
- Jaipur locality suggestions are examples; users can enter another locality or PIN code.
- The seeded `MARKET_DATA` and frontend business assumptions are illustrative, not verified Jaipur-locality figures. Snowflake stores/serves those values but does not make them real-world observations.
- Mode A lets users enter actual rent; other niche-specific inputs remain editable estimates until verified market data is supplied. No locality-level demographic, rent, footfall, ticket-size, or margin feed is currently connected, and mapped business counts are not used as a demand estimate.
- News and scheme eligibility are demo logic, not official live feeds.
