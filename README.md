# VENTURAX AI
Open `index.html` in a browser for the demo dashboard.

With backend + Snowflake:
1. Run `snowflake_setup.sql` in a Snowflake worksheet.
2. Run `pip install -r requirements.txt`
3. Set env: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, (optional) SNOWFLAKE_WAREHOUSE
4. Optional AI & places keys (in env or `.env`): `GEMINI_API_KEY`, `GOOGLE_PLACES_API_KEY`, `MAPPLS_CLIENT_ID`, `MAPPLS_CLIENT_SECRET`
5. `uvicorn main:app --reload` then open http://localhost:8000
The dashboard identifies the financial data source returned by the backend.

## Data sources and limitations
- Nearby mapped businesses and locality lookup use the public [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/) and [Overpass](https://overpass-api.de/) services. The map searches a 2 km radius (up to 100 matching mapped places), and footfall anchors check a 1.5 km radius. OSM coverage is incomplete, so this is not a full business census or verified competitor count. Keep the visible OpenStreetMap attribution and follow the services' usage policies.
- Live weather & 7-day demand outlook use [Open-Meteo](https://open-meteo.com/); 6-digit PIN lookup uses the public India Post PIN API; live local headlines use Google News India RSS; upcoming Indian holiday dates use Google Calendar's public India Holidays ICS feed (merged with seasonal retail windows).
- Jaipur locality suggestions are examples; users can enter another locality or PIN code.
- The seeded `MARKET_DATA` and frontend business assumptions are illustrative, not verified Jaipur-locality figures. Snowflake stores/serves those values but does not make them real-world observations.
- Mode A lets users enter actual rent; other niche-specific inputs remain editable estimates until verified market data is supplied. No locality-level demographic, rent, footfall, ticket-size, or margin feed is currently connected, and mapped business counts are not used as a demand estimate.
- Scheme eligibility and the MUDRA/PMEGP loan EMI simulator are planning estimates, not official bank sanction or subsidy guarantees.
