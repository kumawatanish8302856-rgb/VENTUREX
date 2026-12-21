"""VENTURAX backend. Run: uvicorn main:app --reload
Env: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, GEMINI_API_KEY (optional), GEMINI_MODEL,
     GOOGLE_PLACES_API_KEY (optional), MAPPLS_CLIENT_ID & MAPPLS_CLIENT_SECRET (optional)
Financial inputs may be illustrative estimates; AI only explains the supplied numbers.
"""
import csv, os, re, json, time, httpx
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

def _load_dotenv() -> None:
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.isfile(env_path):
        return
    with open(env_path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

_load_dotenv()

app = FastAPI(title="VENTURAX AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DATA_DIR = Path(__file__).resolve().parent / "data"
JAIPUR_BUSINESS_TYPES = {
    "cafe": "cafe",
    "kirana": "kirana/general store",
    "salon": "salon",
    "medical": "medical store",
    "mobile": "mobile shop",
    "cloud": "cloud kitchen",
    "stationery": "stationery shop",
    "clothing": "clothing store",
}

CITY_COORDS = {
    "Jaipur": (26.9124, 75.7873), "Delhi": (28.6139, 77.2090), "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946), "Pune": (18.5204, 73.8567), "Indore": (22.7196, 75.8577),
    "Kota": (25.2138, 75.8648), "Jodhpur": (26.2389, 73.0243),
}

SCN = {"optimistic": dict(c=1.35, t=1.05, m=.03, r=.95),
       "realistic":  dict(c=1, t=1, m=0, r=1),
       "conservative": dict(c=.6, t=.95, m=-.03, r=1.1)}
DAYS, RAMP = 26, [.5, .7, .85]

class Req(BaseModel):
    city: str
    niche: str
    budget: float
    lang: str = "en"
    area: str = ""

class ActualObservationReq(BaseModel):
    city: str = Field(min_length=1, max_length=80)
    niche: str = Field(min_length=1, max_length=40)
    period_month: date
    days_per_month: int = Field(ge=1, le=31)
    actual_customers_per_day: float = Field(ge=0, le=10000)
    actual_avg_ticket: float = Field(ge=0, le=1000000)
    actual_margin_pct: float = Field(ge=0, le=100)
    actual_rent: float = Field(ge=0, le=100000000)
    actual_staff_cost: float = Field(ge=0, le=100000000)
    actual_other_monthly: float = Field(ge=0, le=100000000)
    actual_monthly_sales: float = Field(ge=0, le=1000000000)
    consent: bool = False

def sf_query(sql, params):
    import snowflake.connector
    con = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"], user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"], database="VENTURAX", schema="MAIN",
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"))
    try:
        cur = con.cursor(snowflake.connector.DictCursor)
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        con.close()

def scenario(m, dyn, s):
    days = dyn["days"] if dyn else DAYS
    ramp_arr = dyn["ramp"] if dyn else RAMP
    seas = dyn["seasonality"] if dyn else [1.0] * 12
    agg_drag = (dyn["agg_drag"] / 100.0) if dyn else 0.0
    eff_margin = max(0.01, m["margin"] / 100.0 + s["m"] - agg_drag)
    fixed = m["rent"] * s["r"] + m["staff"] + m["other"]
    start_mo = datetime.now().month - 1
    cum, pay = -m["budget"], None
    steady_nets = []
    for mo in range(1, 61):
        ramp = ramp_arr[mo - 1] if mo <= 3 else 1.0
        sf = seas[(start_mo + mo - 1) % 12]
        rev = m["cust"] * s["c"] * ramp * sf * m["ticket"] * s["t"] * days
        net = rev * eff_margin - fixed
        cum += net
        if mo > 12 and mo <= 24:
            steady_nets.append(net)
        if pay is None and cum >= 0:
            pay = mo
    avg_net = sum(steady_nets) / len(steady_nets) if steady_nets else net
    return {"monthly_net": round(avg_net), "payback_months": pay}

def _call_gemini(prompt: str) -> str | None:
    """Call Gemini REST API if GEMINI_API_KEY is configured."""
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        return None
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    try:
        r = httpx.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": gemini_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=12,
        )
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None

def explain(summary: dict, lang: str = "en") -> str:
    language_instruction = "Explain in clear Hindi." if lang == "hi" else "Explain in clear English."
    prompt = (language_instruction +
              " This is for a small shopkeeper. Use ONLY these numbers, never invent any:\n" +
              json.dumps(summary))
    return _call_gemini(prompt) or "AI temporarily unavailable. Showing data-only results from Snowflake and the calculation engine."

WEATHER_NICHE_RULES = {
    "cafe": {
        "rain": ("Dine-in may dip during rain, while evening delivery orders rise.", "Keep hot beverages, snacks & spill-proof delivery cups stocked."),
        "hot": ("High afternoon heat shifts footfall to late evening & cold drinks.", "Highlight cold coffee/shakes and run Swiggy/Zomato combos."),
        "cold": ("Cool weather boosts evening hot coffee & snack cravings.", "Promote hot beverages and warm bakery combos in evening hours."),
        "mild": ("Pleasant weather supports steady walk-ins throughout the day.", "Focus on outdoor/window seating and impulse snack upsells."),
    },
    "cloud": {
        "rain": ("Rainy days typically lift online food delivery orders.", "Stock extra tamper-proof packaging, rain covers & prep peak riders."),
        "hot": ("Extreme heat increases lunch & dinner delivery preference.", "Promote combo thalis and cold beverages on delivery apps."),
        "cold": ("Cool weather increases hot meal & soup/biryani orders.", "Keep thermal packaging ready so food stays hot in transit."),
        "mild": ("Normal delivery demand expected across lunch and dinner slots.", "Optimize menu combos to raise average order value."),
    },
    "medical": {
        "rain": ("Monsoon/rainy humidity drives higher seasonal cold & infection demand.", "Prioritize fever, allergy, antiseptic & digestive OTC stock."),
        "hot": ("Heat increases dehydration, skin-care & electrolyte demand.", "Keep ORS, sunscreen, glucose & cooling powders in front display."),
        "cold": ("Drop in temperature lifts cough, cold & joint-care refills.", "Stock winter OTC meds, inhalers, balms & immunity supplements."),
        "mild": ("Steady chronic-care and prescription refill demand expected.", "Focus on monthly chronic-care reminders and fast billing."),
    },
    "kirana": {
        "rain": ("Rain encourages nearby home-delivery & instant-snack purchases.", "Promote WhatsApp local delivery and keep staples/tea/snacks stocked."),
        "hot": ("Warm weather drives high turnover on cold drinks, dairy & ice-cream.", "Verify deep-freezer uptime and stock fast-moving cold SKUs."),
        "cold": ("Cooler weather lifts tea/coffee, dry fruits & evening snack sales.", "Bundle winter staples and promote morning milk/bread delivery."),
        "mild": ("Steady daily household grocery demand expected.", "Keep fresh dairy/produce visible to defend against quick-commerce."),
    },
    "salon": {
        "rain": ("Rain can slow spontaneous walk-ins during peak hours.", "Send WhatsApp reminders for pre-booked slots and off-peak discounts."),
        "hot": ("Heat drives hair-spa, detan & cooling facial demand.", "Bundle detan/cleanup packages for late-afternoon slow hours."),
        "cold": ("Cool, dry weather lifts skin-hydration, hair-spa & wedding prep.", "Promote moisturizing facials and bridal/grooming combos."),
        "mild": ("Comfortable weather supports healthy salon walk-in traffic.", "Focus on weekend pre-bookings and retail hair/skin upsells."),
    },
    "mobile": {
        "rain": ("Heavy rain reduces casual bazaar footfall.", "Offer doorstep repair pickup/drop and waterproof pouch upsells."),
        "hot": ("Afternoon bazaar walk-ins shift toward evenings.", "Schedule repair promotions and accessory deals for 5–9 PM."),
        "cold": ("Pleasant daytime weather supports steady market footfall.", "Highlight fast screen/battery repairs and branded accessories."),
        "mild": ("Normal walk-in flow for accessories and repairs.", "Display fast-moving chargers, cables & tempered glass upfront."),
    },
    "stationery": {
        "rain": ("Rain can disrupt student walk-ins; demand shifts to protective items.", "Keep plastic folders, waterproof covers & bulk xerox ready."),
        "hot": ("Hot afternoons slow midday walk-ins.", "Target morning school hours & evening coaching batch timings."),
        "cold": ("Cool weather supports steady coaching & school-hour footfall.", "Stock exam boards, spiral binding & test-series print supplies."),
        "mild": ("Steady student and office supply demand expected.", "Bundle notebooks, pens & print services for higher ticket size."),
    },
    "clothing": {
        "rain": ("Rain slows open-market browsing and impulse walk-ins.", "Run WhatsApp catalog previews and offer easy exchange assurance."),
        "hot": ("Heat increases demand for breathable cottons & light ethnic wear.", "Feature summer cottons upfront and keep store cooling comfortable."),
        "cold": ("Cooler temperatures lift jackets, shawls & layered festive wear.", "Move knitwear/winter stock to prime display racks."),
        "mild": ("Pleasant weather supports family high-street shopping.", "Focus on festive/wedding curation and combo offers."),
    },
}

def _weather_bucket(tmax: float, tmin: float, rain_mm: float, rainy_days: int) -> str:
    if rainy_days >= 2 or rain_mm >= 10:
        return "rain"
    if tmax >= 35:
        return "hot"
    if tmin <= 15:
        return "cold"
    return "mild"

def _estimate_power_cost(avg_tmax: float, niche: str) -> dict:
    """Estimate monthly cooling/shop electricity units & JVVNL NDS <=5kW bill."""
    base_units = 260 if niche in ("cafe", "cloud", "salon", "kirana") else 170
    cooling_units = max(0, round((avg_tmax - 24) * 18))
    units = base_units + cooling_units
    fixed = 350 if units <= 200 else (450 if units <= 500 else 700)
    energy = min(units, 100) * 7.0 + max(0, units - 100) * 8.5
    return {"units": units, "est_bill": round(fixed + energy), "cooling_units": cooling_units}

def build_weather_insights(data: dict, niche: str) -> dict:
    """Convert raw Open-Meteo JSON into business-actionable metrics."""
    cur = data.get("current", {})
    daily = data.get("daily", {})
    tmax_list = [float(x) for x in (daily.get("temperature_2m_max") or []) if x is not None]
    tmin_list = [float(x) for x in (daily.get("temperature_2m_min") or []) if x is not None]
    rain_list = [float(x) for x in (daily.get("precipitation_sum") or []) if x is not None]
    dates = daily.get("time") or []
    codes = daily.get("weather_code") or []

    avg_tmax = sum(tmax_list) / len(tmax_list) if tmax_list else float(cur.get("temperature_2m") or 28)
    min_temp = min(tmin_list) if tmin_list else float(cur.get("temperature_2m") or 18)
    max_temp = max(tmax_list) if tmax_list else avg_tmax
    total_rain = round(sum(rain_list), 1)
    rainy_days = sum(1 for r in rain_list if r >= 2.0)

    bucket = _weather_bucket(max_temp, min_temp, total_rain, rainy_days)
    rules = WEATHER_NICHE_RULES.get(niche, WEATHER_NICHE_RULES["cafe"])
    impact, action = rules[bucket]
    power = _estimate_power_cost(avg_tmax, niche)

    forecast = [
        {
            "date": dates[i] if i < len(dates) else "",
            "tmax": round(tmax_list[i], 1) if i < len(tmax_list) else None,
            "tmin": round(tmin_list[i], 1) if i < len(tmin_list) else None,
            "rain_mm": round(rain_list[i], 1) if i < len(rain_list) else 0.0,
            "code": codes[i] if i < len(codes) else 0,
        }
        for i in range(min(7, len(dates)))
    ]

    return {
        "source": "Open-Meteo live forecast",
        "current": {
            "temp_c": cur.get("temperature_2m"),
            "humidity_pct": cur.get("relative_humidity_2m"),
            "precip_mm": cur.get("precipitation", 0.0),
            "code": cur.get("weather_code", 0),
        },
        "outlook": {
            "bucket": bucket,
            "max_c": round(max_temp, 1),
            "min_c": round(min_temp, 1),
            "total_rain_mm": total_rain,
            "rainy_days": rainy_days,
        },
        "business": {
            "impact": impact,
            "action": action,
            "power": power,
        },
        "forecast": forecast,
    }

@app.get("/weather")
def weather(
    city: str = Query("Jaipur"),
    niche: str = Query("cafe"),
    lat: float | None = Query(None),
    lon: float | None = Query(None),
):
    coords = (lat, lon) if (lat is not None and lon is not None) else CITY_COORDS.get(city, CITY_COORDS["Jaipur"])
    try:
        r = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": coords[0],
                "longitude": coords[1],
                "current": "temperature_2m,relative_humidity_2m,precipitation,weather_code",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
                "timezone": "Asia/Kolkata",
                "forecast_days": 7,
            },
            timeout=10,
        )
        r.raise_for_status()
        return build_weather_insights(r.json(), niche)
    except Exception as exc:
        return {"error": f"Weather service unavailable: {exc}"}

GOOGLE_PLACE_TYPES = {
    "cafe": ("cafe", "cafe coffee"),
    "kirana": ("supermarket", "grocery kirana"),
    "salon": ("beauty_salon", "salon parlour"),
    "medical": ("pharmacy", "pharmacy medical"),
    "mobile": ("electronics_store", "mobile repair"),
    "cloud": ("restaurant", "cloud kitchen food"),
    "stationery": ("book_store", "stationery"),
    "clothing": ("clothing_store", "clothing boutique"),
}
OVERPASS_URLS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://maps.vk.com/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

def _fetch_google_places(lat: float, lon: float, niche: str) -> dict | None:
    """Optional Google Places Nearby Search when GOOGLE_PLACES_API_KEY is set."""
    api_key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not api_key:
        return None
    ptype, kw = GOOGLE_PLACE_TYPES.get(niche, ("store", niche))
    try:
        r = httpx.get(
            "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
            params={"location": f"{lat},{lon}", "radius": 2000, "type": ptype, "keyword": kw, "key": api_key},
            timeout=10,
        )
        r.raise_for_status()
        results = r.json().get("results") or []
        rated = [x for x in results if isinstance(x.get("rating"), (int, float))]
        avg_rating = round(sum(x["rating"] for x in rated) / len(rated), 2) if rated else None
        top_places = [
            {
                "name": x.get("name", ""),
                "rating": x.get("rating"),
                "reviews": x.get("user_ratings_total", 0),
                "price_level": x.get("price_level"),
            }
            for x in sorted(rated, key=lambda i: (i.get("user_ratings_total", 0), i.get("rating", 0)), reverse=True)[:4]
        ]
        if avg_rating is None:
            gap = "No rated competitors returned in Google Places sample."
        elif avg_rating < 4.0:
            gap = f"Quality gap detected (avg {avg_rating}★): reliable service & hygiene can win share."
        elif avg_rating < 4.3:
            gap = f"Moderate quality bar (avg {avg_rating}★): clear differentiation & reviews matter."
        else:
            gap = f"Strong incumbents (avg {avg_rating}★): compete on convenience, speed, or niche pricing."
        return {
            "source": "Google Places Nearby (2 km)",
            "count": len(results),
            "avg_rating": avg_rating,
            "rated_count": len(rated),
            "top_places": top_places,
            "gap_insight": gap,
        }
    except Exception:
        return None

MAPPLS_KEYWORDS = {
    "cafe": "cafe;coffee",
    "kirana": "grocery;supermarket",
    "salon": "beauty parlour;salon",
    "medical": "pharmacy;medical store",
    "mobile": "mobile shop;electronics",
    "cloud": "restaurant;food",
    "stationery": "stationery;book store",
    "clothing": "clothing;garments",
}
_MAPPLS_TOKEN_CACHE = {"token": None, "exp": 0.0}
_MAPPLS_RESULT_CACHE: dict[tuple, tuple[float, dict]] = {}

def _get_mappls_token() -> str | None:
    """Return a Mappls OAuth bearer token from cache, env, or client credentials."""
    static_tok = os.environ.get("MAPPLS_ACCESS_TOKEN") or os.environ.get("MAPPLS_API_KEY")
    cid = os.environ.get("MAPPLS_CLIENT_ID")
    csec = os.environ.get("MAPPLS_CLIENT_SECRET")
    if cid and csec:
        if _MAPPLS_TOKEN_CACHE["token"] and time.time() < _MAPPLS_TOKEN_CACHE["exp"] - 60:
            return _MAPPLS_TOKEN_CACHE["token"]
        try:
            r = httpx.post(
                "https://outpost.mappls.com/api/security/oauth/token",
                data={"grant_type": "client_credentials", "client_id": cid, "client_secret": csec},
                timeout=10,
            )
            if r.status_code == 200:
                j = r.json()
                _MAPPLS_TOKEN_CACHE["token"] = j.get("access_token")
                _MAPPLS_TOKEN_CACHE["exp"] = time.time() + int(j.get("expires_in", 3600))
                return _MAPPLS_TOKEN_CACHE["token"]
        except Exception:
            return None
    return static_tok

def _fetch_mappls_places(lat: float, lon: float, niche: str) -> dict | None:
    """Optional Mappls Nearby Places lookup when Mappls credentials are configured."""
    token = _get_mappls_token()
    if not token:
        return None
    cache_key = (round(lat, 2), round(lon, 2), niche, token[-6:])
    cached = _MAPPLS_RESULT_CACHE.get(cache_key)
    if cached and time.time() - cached[0] < 600:
        return cached[1]
    kw = MAPPLS_KEYWORDS.get(niche, niche)
    try:
        base_params = {"keywords": kw, "refLocation": f"{lat},{lon}", "radius": 2000}
        attempts = [
            ("https://search.mappls.com/search/places/nearby/json", {**base_params, "access_token": token}, {}),
            ("https://search.mappls.com/search/places/nearby/json", base_params, {"Authorization": f"bearer {token}"}),
            ("https://atlas.mappls.com/api/places/nearby/json", base_params, {"Authorization": f"Bearer {token}"}),
        ]
        r = None
        for url, params, headers in attempts:
            r = httpx.get(url, params=params, headers=headers, timeout=8)
            if r.status_code == 200:
                break
        if r is None or r.status_code != 200:
            j = r.json() if (r is not None and "json" in (r.headers.get("content-type") or "")) else {}
            err_code = j.get("error") or f"HTTP {r.status_code if r is not None else 'ERR'}"
            desc = j.get("error_description") or ""
            safe_err = f"{err_code}: Mappls rejected the configured key/token" if token in desc or err_code == "invalid_token" else (desc or err_code)
            out = {"source": "Mappls Nearby (2 km)", "error": safe_err, "count": 0, "top_places": []}
            _MAPPLS_RESULT_CACHE[cache_key] = (time.time(), out)
            return out
        payload = r.json()
        locs = payload.get("suggestedLocations") or []
        total = (payload.get("pageInfo") or {}).get("totalHits") or len(locs)
        top = [
            {"name": x.get("placeName", ""), "address": x.get("placeAddress", ""), "dist_m": x.get("distance")}
            for x in locs[:5]
        ]
        out = {"source": "Mappls Nearby (2 km)", "count": int(total), "top_places": top}
        _MAPPLS_RESULT_CACHE[cache_key] = (time.time(), out)
        return out
    except Exception as exc:
        return {"source": "Mappls Nearby (2 km)", "error": str(exc), "count": 0, "top_places": []}

_ANCHOR_CACHE: dict[tuple, tuple[float, dict]] = {}

def _build_anchor_payload(counts: dict, niche: str, source: str) -> dict:
    """Compute niche-aware 0-100 footfall score & insight from anchor counts."""
    raw_score = min(100, counts["education"] * 6 + counts["healthcare"] * 5 + counts["transit"] * 4 + counts["retail_hub"] * 10)
    tier = "High" if raw_score >= 60 else ("Moderate" if raw_score >= 25 else "Low (sparse OSM)")
    if niche in ("cafe", "stationery", "cloud"):
        focus = f"Student & youth pull: {counts['education']} schools/colleges and {counts['transit']} transit stops mapped."
    elif niche == "medical":
        focus = f"Prescription catchment: {counts['healthcare']} hospitals/clinics and {counts['transit']} transit stops mapped."
    else:
        focus = f"Walk-in catchment: {counts['retail_hub']} retail hubs, {counts['transit']} transit stops & {counts['education']} schools mapped."
    return {"counts": counts, "footfall_score": raw_score, "tier": tier, "insight": focus, "source": source}

def _score_anchors(elements: list, niche: str) -> dict:
    """Count footfall anchors by category and build a niche-aware score (0-100)."""
    counts = {"education": 0, "healthcare": 0, "transit": 0, "retail_hub": 0}
    for el in elements:
        tags = el.get("tags") or {}
        am = tags.get("amenity", "")
        sh = tags.get("shop", "")
        if am in ("school", "college", "university"):
            counts["education"] += 1
        elif am in ("hospital", "clinic"):
            counts["healthcare"] += 1
        elif tags.get("highway") == "bus_stop" or tags.get("railway") in ("station", "subway_entrance"):
            counts["transit"] += 1
        elif sh in ("mall", "supermarket", "department_store"):
            counts["retail_hub"] += 1
    return _build_anchor_payload(counts, niche, "OpenStreetMap 1.5 km anchors")

def _fetch_overpass_mirror(url: str, q: str) -> list | None:
    try:
        r = httpx.post(url, data={"data": q}, headers={"Accept": "*/*", "User-Agent": "VENTURAX-AI/1.0"}, timeout=8)
        if r.status_code == 200 and "json" in (r.headers.get("content-type") or ""):
            els = r.json().get("elements")
            if isinstance(els, list):
                return els
    except Exception:
        return None
    return None

def _fetch_nominatim_anchors(lat: float, lon: float, niche: str) -> dict | None:
    """Fast bounded Nominatim fallback when public Overpass mirrors are saturated."""
    vb = f"{lon - 0.015:.4f},{lat + 0.015:.4f},{lon + 0.015:.4f},{lat - 0.015:.4f}"
    queries = [("school", "education"), ("hospital", "healthcare"), ("bus stop", "transit"), ("supermarket", "retail_hub")]
    counts = {"education": 0, "healthcare": 0, "transit": 0, "retail_hub": 0}
    headers = {"User-Agent": "VENTURAX-AI/1.0", "Accept": "application/json"}
    ok = False
    for q_term, bucket in queries:
        try:
            r = httpx.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q_term, "format": "json", "limit": 20, "viewbox": vb, "bounded": 1, "countrycodes": "in"},
                headers=headers,
                timeout=8,
            )
            if r.status_code == 200 and isinstance(r.json(), list):
                counts[bucket] = len(r.json())
                ok = True
        except Exception:
            continue
    return _build_anchor_payload(counts, niche, "OpenStreetMap Nominatim 1.5 km fallback") if ok else None

def _get_osm_anchors(lat: float, lon: float, niche: str) -> dict | None:
    cache_key = (round(lat, 2), round(lon, 2), niche)
    cached = _ANCHOR_CACHE.get(cache_key)
    if cached and time.time() - cached[0] < 1800:
        return cached[1]
    q = (
        f'[out:json][timeout:7];('
        f'node["amenity"~"school|college|hospital|clinic"](around:1500,{lat},{lon});'
        f'node["highway"="bus_stop"](around:1500,{lat},{lon});'
        f'node["shop"="supermarket"](around:1500,{lat},{lon});'
        f');out qt 120;'
    )
    anchors = None
    pool = ThreadPoolExecutor(max_workers=len(OVERPASS_URLS))
    try:
        futs = [pool.submit(_fetch_overpass_mirror, u, q) for u in OVERPASS_URLS]
        for fut in as_completed(futs):
            els = fut.result()
            if els is not None:
                anchors = _score_anchors(els, niche)
                break
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    if anchors is None:
        anchors = _fetch_nominatim_anchors(lat, lon, niche)
    if anchors is not None:
        _ANCHOR_CACHE[cache_key] = (time.time(), anchors)
    return anchors

@app.get("/locality-intel")
def locality_intel(
    city: str = Query("Jaipur"),
    niche: str = Query("cafe"),
    lat: float | None = Query(None),
    lon: float | None = Query(None),
):
    coords = (lat, lon) if (lat is not None and lon is not None) else CITY_COORDS.get(city, CITY_COORDS["Jaipur"])
    places = _fetch_google_places(coords[0], coords[1], niche)
    mappls = _fetch_mappls_places(coords[0], coords[1], niche)
    anchors = _get_osm_anchors(coords[0], coords[1], niche)
    return {"anchors": anchors, "google_places": places, "mappls_places": mappls}

def _match_supported_city(district: str, state: str) -> str | None:
    d = (district or "").lower()
    s = (state or "").lower()
    if "delhi" in d or "delhi" in s:
        return "Delhi"
    if "mumbai" in d:
        return "Mumbai"
    if "bengaluru" in d or "bangalore" in d:
        return "Bengaluru"
    for city in CITY_COORDS:
        if city.lower() in d:
            return city
    return None

@app.get("/pincode/{pin}")
def lookup_pincode(pin: str):
    clean = (pin or "").strip()
    if not re.fullmatch(r"\d{6}", clean):
        return {"error": "Enter a valid 6-digit Indian PIN code."}
    try:
        r = httpx.get(f"https://api.postalpincode.in/pincode/{clean}", timeout=10)
        r.raise_for_status()
        payload = r.json()
        entry = payload[0] if isinstance(payload, list) and payload else {}
        if entry.get("Status") != "Success" or not entry.get("PostOffice"):
            return {"error": f"PIN code {clean} not found in India Post directory."}
        offices = entry["PostOffice"]
        first = offices[0]
        district = first.get("District", "")
        state = first.get("State", "")
        division = first.get("Division", "")
        block = first.get("Block", "")
        branch_cnt = sum(1 for o in offices if (o.get("BranchType") or "").lower().startswith("branch"))
        is_rural = branch_cnt > len(offices) / 2 and "city" not in division.lower()
        areas = list(dict.fromkeys(o.get("Name", "") for o in offices if o.get("Name")))[:6]
        return {
            "source": "India Post PIN API",
            "pincode": clean,
            "district": district,
            "state": state,
            "division": division,
            "block": block,
            "areas": areas,
            "matched_city": _match_supported_city(district, state),
            "is_rural": is_rural,
        }
    except Exception as exc:
        return {"error": f"PIN code lookup unavailable: {exc}"}

NEWS_NICHE_TERMS = {
    "cafe": "cafe restaurant FSSAI",
    "kirana": "grocery kirana blinkit zepto",
    "salon": "salon beauty parlour retail",
    "medical": "pharmacy chemist drug licence",
    "mobile": "smartphone mobile retail",
    "cloud": "cloud kitchen Swiggy Zomato",
    "stationery": "coaching school stationery",
    "clothing": "garments apparel textile retail",
}
_HIGH_IMPACT_WORDS = ("fssai", "gst", "rent", "hike", "tax", "ban", "fine", "licence", "license", "blinkit", "zepto", "raid", "tariff")
_MED_IMPACT_WORDS = ("festival", "wedding", "demand", "retail", "store", "mall", "swiggy", "zomato", "subsidy", "loan")

def _news_impact(title: str) -> str:
    low = title.lower()
    if any(w in low for w in _HIGH_IMPACT_WORDS):
        return "high"
    if any(w in low for w in _MED_IMPACT_WORDS):
        return "medium"
    return "low"

def _fetch_rss_items(query: str, limit: int = 5) -> list[dict]:
    r = httpx.get(
        "https://news.google.com/rss/search",
        params={"q": query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"},
        timeout=10,
    )
    r.raise_for_status()
    root = ET.fromstring(r.text)
    items = []
    for node in root.findall(".//item")[:limit]:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        pub = (node.findtext("pubDate") or "").strip()
        src_el = node.find("source")
        src = (src_el.text or "").strip() if src_el is not None and src_el.text else "Google News"
        if title:
            items.append({
                "title": title,
                "link": link if link.startswith("http") else "",
                "published": pub[:16],
                "source": src,
                "impact": _news_impact(title),
            })
    return items

@app.get("/local-news")
def local_news(
    city: str = Query("Jaipur"),
    niche: str = Query("cafe"),
    area: str = Query(""),
    lang: str = Query("en"),
):
    terms = NEWS_NICHE_TERMS.get(niche, "retail business")
    loc = f"{area.strip()} {city}".strip() if area.strip() and not area.strip().isdigit() else city
    try:
        items = _fetch_rss_items(f"{loc} ({terms})", limit=5)
        if len(items) < 3 and loc != city:
            items = _fetch_rss_items(f"{city} ({terms})", limit=5)
        if len(items) < 2:
            items = _fetch_rss_items(f"{city} retail market commercial rent", limit=5)
        summary = None
        if items:
            headlines = "\n".join(f"- {x['title']}" for x in items[:4])
            lang_line = "Write 2 crisp bullet takeaways in Hindi." if lang == "hi" else "Write 2 crisp bullet takeaways in English."
            summary = _call_gemini(
                f"{lang_line} Summarize practical shopkeeper risks/opportunities for a {niche} in {loc} using ONLY these headlines:\n{headlines}"
            )
        return {"source": "Google News RSS (India)", "query": loc, "items": items, "summary": summary}
    except Exception as exc:
        return {"error": f"Live news unavailable: {exc}", "items": []}

_ICS_CACHE = {"events": [], "fetched_at": 0.0}
INDIA_HOLIDAY_ICS = "https://calendar.google.com/calendar/ical/en.indian%23holiday%40group.v.calendar.google.com/public/basic.ics"

RETAIL_SEASON_WINDOWS = [
    ((11, 12, 1, 2), ("salon", "clothing", "kirana", "cafe"), "Winter Wedding / Saava Peak", "Stock ethnic/bridal packs, dry fruits & festive gifting 2–3 weeks early."),
    ((1, 2, 3), ("stationery", "cafe", "mobile"), "Board & Coaching Exam Season", "Keep exam stationery, xerox paper, coffee combos & budget accessories ready."),
    ((4, 6, 7), ("stationery", "clothing"), "School & Coaching Reopening", "Stock notebooks, uniforms, school bags & art kits ahead of batch starts."),
    ((7, 8, 9), ("medical", "cloud", "kirana"), "Monsoon Demand Shift", "Increase fever/allergy OTC stock, delivery packaging & home-delivery focus."),
    ((10, 11), ("clothing", "kirana", "mobile", "salon", "cafe"), "Navratri–Diwali Mega Peak", "Lock festive inventory & supplier credit 3 weeks before Dhanteras/Diwali."),
]

_NICHE_HOLIDAY_TIPS = {
    "cafe": "Run holiday/weekend group combos and extend evening service hours.",
    "cloud": "Boost Swiggy/Zomato holiday party combos & prep extra packaging.",
    "kirana": "Stock festival pooja items, sweets, dry fruits & cold beverages early.",
    "salon": "Push festive/grooming advance booking slots 5–7 days prior.",
    "medical": "Ensure uninterrupted pharmacist staffing & emergency OTC stock.",
    "mobile": "Highlight festive cashback, EMI offers & gift-ready accessories.",
    "stationery": "Adjust hours for school/holiday shifts; push holiday craft kits.",
    "clothing": "Feature festive/ethnic bundles and clear last-season sizes.",
}

def _fetch_india_holidays() -> list[tuple[date, str]]:
    """Fetch public Indian holidays from Google Calendar ICS with 6-hour cache."""
    if _ICS_CACHE["events"] and time.time() - _ICS_CACHE["fetched_at"] < 21600:
        return _ICS_CACHE["events"]
    r = httpx.get(INDIA_HOLIDAY_ICS, timeout=10)
    r.raise_for_status()
    parsed = []
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", r.text, re.S):
        dt_m = re.search(r"DTSTART;VALUE=DATE:(\d{8})", block)
        sm_m = re.search(r"SUMMARY:([^\r\n]+)", block)
        if not dt_m or not sm_m:
            continue
        raw_d = dt_m.group(1)
        ev_date = date(int(raw_d[:4]), int(raw_d[4:6]), int(raw_d[6:8]))
        title = sm_m.group(1).replace("\\,", ",").strip()
        parsed.append((ev_date, title))
    parsed.sort(key=lambda x: x[0])
    _ICS_CACHE["events"] = parsed
    _ICS_CACHE["fetched_at"] = time.time()
    return parsed

@app.get("/peak-calendar")
def peak_calendar(
    niche: str = Query("cafe"),
    city: str = Query("Jaipur"),
    days: int = Query(45, ge=7, le=90),
):
    today = datetime.now().date()
    end_date = today + timedelta(days=days)
    tip = _NICHE_HOLIDAY_TIPS.get(niche, _NICHE_HOLIDAY_TIPS["cafe"])
    upcoming = []
    source = "Google India Public Calendar (ICS)"
    try:
        for ev_date, title in _fetch_india_holidays():
            if today <= ev_date <= end_date:
                delta = (ev_date - today).days
                upcoming.append({
                    "date": ev_date.isoformat(),
                    "days_left": delta,
                    "name": title,
                    "kind": "holiday",
                    "action": tip,
                })
    except Exception:
        source = "Seasonal retail calendar (ICS offline)"

    active_windows = [
        {"name": name, "action": action, "relevant": niche in niches}
        for months, niches, name, action in RETAIL_SEASON_WINDOWS
        if today.month in months
    ]
    return {
        "source": source,
        "city": city,
        "niche": niche,
        "window_days": days,
        "events": upcoming[:8],
        "seasons": active_windows,
    }

@app.get("/")
def home():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))

@app.get("/health")
def health():
    return {"ok": True}

@app.get("/jaipur-evidence")
def jaipur_evidence(business_type: str = Query(""), locality: str = Query("")):
    if business_type and business_type not in JAIPUR_BUSINESS_TYPES:
        raise HTTPException(status_code=422, detail="Unsupported Jaipur business type.")

    data_path = DATA_DIR / "jaipur_business_cost_data.csv"
    sources_path = DATA_DIR / "jaipur_sources.csv"
    if not data_path.is_file() or not sources_path.is_file():
        raise HTTPException(status_code=503, detail="Jaipur evidence files are unavailable.")

    with data_path.open(encoding="utf-8-sig", newline="") as source_file:
        records = list(csv.DictReader(source_file))
    with sources_path.open(encoding="utf-8-sig", newline="") as source_file:
        source_catalog = list(csv.DictReader(source_file))

    source_by_url = {source["url"]: source for source in source_catalog}
    allowed_types = {JAIPUR_BUSINESS_TYPES[business_type].casefold(), "all (generic shop)"} if business_type else None
    result = []
    for record in records:
        if record["metric"] == "monthly_sales" and "all small retail" in record["notes"].casefold():
            record["business_type"] = "all small retail"
        if allowed_types and record["business_type"].casefold() not in allowed_types:
            continue
        urls = [url.strip() for url in record["source_url"].split(" | ") if url.strip()]
        titles = [title.strip() for title in record["source_title"].split(" | ") if title.strip()]
        record["sources"] = [
            {
                "title": titles[index] if index < len(titles) else source_by_url.get(url, {}).get("title", url),
                "url": url,
                "publisher": source_by_url.get(url, {}).get("publisher", ""),
            }
            for index, url in enumerate(urls)
        ]
        result.append(record)

    return {
        "city": "Jaipur",
        "selected_locality": locality.strip(),
        "business_type": business_type,
        "records": result,
        "source_count": len(source_catalog),
    }

@app.post("/analyze")
def analyze(q: Req):
    area = (q.area or "").strip()
    rows = []
    is_locality = False
    if area:
        rows = sf_query("""SELECT l.AVG_CUSTOMERS_PER_DAY cust, l.AVG_TICKET ticket, l.AVG_MARGIN_PCT margin,
                                  l.AVG_RENT rent, l.AVG_STAFF_COST staff, l.OTHER_MONTHLY other, l.SETUP_COST setup,
                                  COALESCE(cd.LICENCE_COST, 0) licence_cost,
                                  l.DEMAND_TREND trend, l.INSIGHT insight, l.SOURCE, l.UPDATED_ON, l.DATA_STATUS,
                                  cd.SOURCE cost_source, cd.UPDATED_ON cost_updated, cd.DATA_STATUS cost_status,
                                  c.COMPETITOR_COUNT comp_count, c.SOURCE comp_source,
                                  c.UPDATED_ON comp_updated, c.DATA_STATUS comp_status
                           FROM LOCALITY_DATA l
                           LEFT JOIN COST_DATA cd ON l.NICHE=cd.NICHE
                           LEFT JOIN COMPETITORS c
                             ON LOWER(l.AREA)=LOWER(c.AREA) AND LOWER(l.CITY)=LOWER(c.CITY) AND l.NICHE=c.NICHE
                           WHERE LOWER(l.AREA)=LOWER(%s) AND LOWER(l.CITY)=LOWER(%s) AND l.NICHE=%s""",
                        (area, q.city, q.niche))
        is_locality = bool(rows)
    if not rows:
        rows = sf_query("""SELECT m.AVG_CUSTOMERS_PER_DAY cust, m.AVG_TICKET ticket, m.AVG_MARGIN_PCT margin,
                                  m.AVG_RENT rent, c.AVG_STAFF_COST staff, c.OTHER_MONTHLY other, c.SETUP_COST setup,
                                  c.LICENCE_COST licence_cost, c.SOURCE cost_source,
                                  c.UPDATED_ON cost_updated, c.DATA_STATUS cost_status,
                                  m.DEMAND_TREND trend, m.SOURCE, m.UPDATED_ON, m.DATA_STATUS
                           FROM MARKET_DATA m JOIN COST_DATA c ON m.NICHE=c.NICHE
                           WHERE m.NICHE=%s AND m.CITY=%s""", (q.niche, q.city))
    if not rows:
        return {"error": "Insufficient data: this city and niche combination is unavailable.", "confidence": 0}
    r = {k.lower(): (float(v) if isinstance(v, Decimal) else v) for k, v in rows[0].items()}
    insight = r.pop("insight", "")
    comp_count = r.pop("comp_count", None)
    comp_source = r.pop("comp_source", None)
    dyn_rows = sf_query("""SELECT DAYS_PER_MONTH days, RAMP_M1, RAMP_M2, RAMP_M3, AGGREGATOR_DRAG_PCT agg_drag,
                                  SEASONALITY, SOURCE, UPDATED_ON, DATA_STATUS
                           FROM NICHE_DYNAMICS WHERE NICHE=%s""", (q.niche,))
    dyn = None
    if dyn_rows:
        dr = {k.lower(): (float(v) if isinstance(v, Decimal) else v) for k, v in dyn_rows[0].items()}
        seas = json.loads(dr["seasonality"]) if isinstance(dr["seasonality"], str) else dr["seasonality"]
        dyn = {
            "days": int(dr["days"]),
            "ramp": [float(dr["ramp_m1"]), float(dr["ramp_m2"]), float(dr["ramp_m3"])],
            "agg_drag": float(dr["agg_drag"]),
            "seasonality": [float(x) for x in seas],
            "source": dr["source"],
            "updated": str(dr["updated_on"]),
            "status": dr["data_status"] or "ESTIMATE",
        }
    capex_rows = sf_query("""SELECT DEPOSIT, INTERIORS, EQUIPMENT, INVENTORY, TOTAL_SETUP, WORKING_CAP_2MO,
                                    SOURCE, UPDATED_ON, DATA_STATUS
                             FROM CAPEX_BREAKDOWN WHERE NICHE=%s""", (q.niche,))
    capex = None
    if capex_rows:
        cr = {k.lower(): (int(v) if isinstance(v, (Decimal, int, float)) else v) for k, v in capex_rows[0].items()}
        capex = cr
    src_entry = {
        "dataset": "LOCALITY_DATA" if is_locality else "MARKET_DATA",
        "source": r["source"],
        "updated": str(r["updated_on"]),
        "status": r.get("data_status") or "ESTIMATE",
    }
    if is_locality:
        src_entry["locality"] = area
    sources = [src_entry]
    if r.get("cost_source"):
        sources.append({
            "dataset": "COST_DATA",
            "source": r["cost_source"],
            "updated": str(r.get("cost_updated") or ""),
            "status": r.get("cost_status") or "ESTIMATE",
        })
    if comp_source:
        sources.append({
            "dataset": "COMPETITORS",
            "source": comp_source,
            "updated": str(r.get("comp_updated") or ""),
            "status": r.get("comp_status") or "ESTIMATE",
        })
    if dyn:
        sources.append({
            "dataset": "NICHE_DYNAMICS",
            "source": dyn["source"],
            "updated": dyn["updated"],
            "status": dyn["status"],
        })
    if capex:
        sources.append({
            "dataset": "CAPEX_BREAKDOWN",
            "source": capex["source"],
            "updated": str(capex["updated_on"]),
            "status": capex["data_status"] or "ESTIMATE",
        })

    required_datasets = {"LOCALITY_DATA" if is_locality else "MARKET_DATA", "COST_DATA", "NICHE_DYNAMICS"}
    unavailable_sources = [
        source["dataset"] for source in sources
        if source["dataset"] in required_datasets and source["status"] != "OBSERVED"
    ]
    if not dyn:
        unavailable_sources.append("NICHE_DYNAMICS")
    if unavailable_sources:
        return {
            "data_available": False,
            "error": "Financial projections are unavailable until the required inputs are supported by observed data.",
            "missing_metrics": ["customers/day", "average bill", "gross margin", "operating costs", "working days and seasonality"],
            "sources": sources,
            "confidence": 0,
        }

    m = {**r, "budget": q.budget}
    result = {name: scenario(m, dyn, s) for name, s in SCN.items()}
    resp = {"inputs": m, "scenarios": result, "confidence": 82 if is_locality else 70,
            "sources": sources,
            "dynamics": dyn,
            "capex": capex,
            "locality_insight": insight,
            "competitor_estimate": int(comp_count) if comp_count is not None else None,
            "competitor_source": comp_source,
            "explanation": explain(result, q.lang)}
    return resp

@app.post("/actual-results")
def save_actual_results(q: ActualObservationReq):
    if not q.consent:
        raise HTTPException(status_code=400, detail="Consent is required before actual results can be saved.")
    if os.environ.get("ACTUAL_DATA_SUBMISSIONS_ENABLED", "").lower() != "true":
        raise HTTPException(status_code=503, detail="Actual-results submissions are disabled by the operator.")
    if q.niche not in GOOGLE_PLACE_TYPES:
        raise HTTPException(status_code=422, detail="Unsupported business category.")
    if not q.city.strip() or q.period_month.day != 1:
        raise HTTPException(status_code=422, detail="Enter a city and the first day of the observation month.")

    actual_net = (
        q.actual_monthly_sales * q.actual_margin_pct / 100
        - q.actual_rent - q.actual_staff_cost - q.actual_other_monthly
    )

    sf_query(
        """INSERT INTO ACTUAL_OBSERVATIONS (
             CITY, NICHE, PERIOD_MONTH, DAYS_PER_MONTH, ACTUAL_CUSTOMERS_PER_DAY,
             ACTUAL_AVG_TICKET, ACTUAL_MARGIN_PCT, ACTUAL_RENT, ACTUAL_STAFF_COST,
             ACTUAL_OTHER_MONTHLY, ACTUAL_MONTHLY_SALES, ACTUAL_MONTHLY_NET,
             CONSENT_GIVEN, CONSENT_TEXT_VERSION, SOURCE, DATA_STATUS
           ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE,
                     'actual-results-v1', 'CONSENTED_USER_INPUT', 'USER_REPORTED_UNVERIFIED')""",
        (
            q.city.strip(), q.niche, q.period_month, q.days_per_month,
            q.actual_customers_per_day, q.actual_avg_ticket, q.actual_margin_pct,
            q.actual_rent, q.actual_staff_cost, q.actual_other_monthly,
            q.actual_monthly_sales, round(actual_net, 2),
        ),
    )
    return {
        "saved": True,
        "data_status": "USER_REPORTED_UNVERIFIED",
        "actual_monthly_net": round(actual_net, 2),
        "used_in_forecasts": False,
    }
