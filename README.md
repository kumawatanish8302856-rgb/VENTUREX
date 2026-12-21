# VENTURAX AI

VENTURAX AI is a business-planning dashboard. You can try the interface with its built-in demo estimates, or connect Snowflake for configured market data.

## Run locally on Windows

1. Open PowerShell in the project folder.
2. Create a virtual environment and install dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Start the local web server:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
   ```

4. Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser. The health endpoint is [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health).

Snowflake is not required to run the dashboard. Without Snowflake credentials, the frontend uses its built-in demo estimates. To stop the server, press `Ctrl+C` in PowerShell.

For a frontend-only preview, you can also open `index.html` directly in a browser; backend-powered features will not be available.

## Optional: connect Snowflake

1. Run `snowflake_setup.sql` in a Snowflake worksheet.
2. Create a `.env` file in the project folder with your Snowflake credentials:

   ```text
   SNOWFLAKE_ACCOUNT=your_account
   SNOWFLAKE_USER=your_user
   SNOWFLAKE_PASSWORD=your_password
   SNOWFLAKE_WAREHOUSE=your_warehouse
   ```

   `SNOWFLAKE_WAREHOUSE` is optional. Do not commit `.env` or share your credentials.
3. Restart the local server. The dashboard identifies the financial data source returned by the backend.

Optional integrations can be configured through environment variables or `.env`: `GEMINI_API_KEY`, `GEMINI_MODEL`, `GOOGLE_PLACES_API_KEY`, `MAPPLS_CLIENT_ID`, and `MAPPLS_CLIENT_SECRET`.

## Data sources and limitations

- Nearby mapped businesses and locality lookup use the public [OpenStreetMap Nominatim](https://nominatim.openstreetmap.org/) and [Overpass](https://overpass-api.de/) services. The map searches a 2 km radius (up to 100 matching mapped places), and footfall anchors check a 1.5 km radius. OSM coverage is incomplete, so this is not a full business census or verified competitor count. Keep the visible OpenStreetMap attribution and follow the services' usage policies.
- Live weather and the 7-day demand outlook use [Open-Meteo](https://open-meteo.com/); 6-digit PIN lookup uses the public India Post PIN API; live local headlines use Google News India RSS; upcoming Indian holiday dates use Google Calendar's public India Holidays ICS feed, merged with seasonal retail windows.
- Jaipur locality suggestions are examples; users can enter another locality or PIN code.
- The seeded `MARKET_DATA` and frontend business assumptions are illustrative, not verified Jaipur-locality figures. Snowflake stores and serves those values but does not make them real-world observations.
- Mode A lets users enter actual rent; other niche-specific inputs remain editable estimates until verified market data is supplied. No locality-level demographic, rent, footfall, ticket-size, or margin feed is currently connected, and mapped business counts are not used as a demand estimate.
- Scheme eligibility and the MUDRA/PMEGP loan EMI simulator are planning estimates, not official bank sanction or subsidy guarantees.
