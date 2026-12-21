"""VENTURAX backend. Run: uvicorn main:app --reload
Env: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, GEMINI_API_KEY (optional), GEMINI_MODEL,
     GOOGLE_PLACES_API_KEY (optional), MAPPLS_CLIENT_ID & MAPPLS_CLIENT_SECRET (optional)
Financial inputs may be illustrative estimates; AI only explains the supplied numbers.
"""
import os, re, json, time, uuid, tempfile, threading, httpx
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from decimal import Decimal
from urllib.parse import quote_plus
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
    kw = MAPPLS_KEYWORDS.get(niche, niche)
    has_oauth = bool(os.environ.get("MAPPLS_CLIENT_ID") and os.environ.get("MAPPLS_CLIENT_SECRET"))
    try:
        base_params = {"keywords": kw, "refLocation": f"{lat},{lon}", "radius": 2000}
        if not has_oauth:
            r = httpx.get(
                "https://search.mappls.com/search/places/nearby/json",
                params={**base_params, "access_token": token},
                timeout=10,
            )
        else:
            r = httpx.get(
                "https://atlas.mappls.com/api/places/nearby/json",
                params=base_params,
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            if r.status_code == 401:
                r = httpx.get(
                    "https://atlas.mappls.com/api/places/nearby/json",
                    params={**base_params, "access_token": token},
                    timeout=10,
                )
        if r.status_code != 200:
            j = r.json() if "json" in (r.headers.get("content-type") or "") else {}
            err_code = j.get("error") or f"HTTP {r.status_code}"
            desc = j.get("error_description") or ""
            safe_err = f"{err_code}: Mappls rejected the configured key/token" if token in desc or err_code == "invalid_token" else (desc or err_code)
            return {"source": "Mappls Nearby (2 km)", "error": safe_err, "count": 0, "top_places": []}
        locs = r.json().get("suggestedLocations") or []
        top = [
            {"name": x.get("placeName", ""), "address": x.get("placeAddress", ""), "dist_m": x.get("distance")}
            for x in locs[:5]
        ]
        return {"source": "Mappls Nearby (2 km)", "count": len(locs), "top_places": top}
    except Exception as exc:
        return {"source": "Mappls Nearby (2 km)", "error": str(exc), "count": 0, "top_places": []}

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
    raw_score = min(100, counts["education"] * 6 + counts["healthcare"] * 5 + counts["transit"] * 4 + counts["retail_hub"] * 10)
    tier = "High" if raw_score >= 60 else ("Moderate" if raw_score >= 25 else "Low (sparse OSM)")
    if niche in ("cafe", "stationery", "cloud"):
        focus = f"Student & youth pull: {counts['education']} schools/colleges and {counts['transit']} transit stops mapped."
    elif niche == "medical":
        focus = f"Prescription catchment: {counts['healthcare']} hospitals/clinics and {counts['transit']} transit stops mapped."
    else:
        focus = f"Walk-in catchment: {counts['retail_hub']} retail hubs, {counts['transit']} transit stops & {counts['education']} schools mapped."
    return {"counts": counts, "footfall_score": raw_score, "tier": tier, "insight": focus}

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
    q = (
        f'[out:json][timeout:15];('
        f'node["amenity"~"school|college|hospital|clinic"](around:1500,{coords[0]},{coords[1]});'
        f'node["highway"="bus_stop"](around:1500,{coords[0]},{coords[1]});'
        f'node["shop"="supermarket"](around:1500,{coords[0]},{coords[1]});'
        f');out qt 120;'
    )
    anchors = None
    for url in OVERPASS_URLS:
        try:
            r = httpx.post(
                url,
                data={"data": q},
                headers={"Accept": "*/*", "User-Agent": "VENTURAX-AI/1.0"},
                timeout=20,
            )
            if r.status_code == 200 and "json" in (r.headers.get("content-type") or ""):
                els = r.json().get("elements") or []
                anchors = {**_score_anchors(els, niche), "source": "OpenStreetMap 1.5 km anchors"}
                break
        except Exception:
            continue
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

@app.post("/analyze")
def analyze(q: Req):
    if not (os.environ.get("SNOWFLAKE_ACCOUNT") and os.environ.get("SNOWFLAKE_USER") and os.environ.get("SNOWFLAKE_PASSWORD")):
        return {"error": "Snowflake credentials not configured; frontend uses built-in demo estimates.", "confidence": 0}
    area = (q.area or "").strip()
    rows = []
    is_locality = False
    try:
        if area:
            rows = sf_query("""SELECT l.AVG_CUSTOMERS_PER_DAY cust, l.AVG_TICKET ticket, l.AVG_MARGIN_PCT margin,
                                      l.AVG_RENT rent, l.AVG_STAFF_COST staff, l.OTHER_MONTHLY other, l.SETUP_COST setup,
                                      COALESCE(cd.LICENCE_COST, 0) licence_cost,
                                      l.DEMAND_TREND trend, l.INSIGHT insight, l.SOURCE, l.UPDATED_ON,
                                      c.COMPETITOR_COUNT comp_count, c.SOURCE comp_source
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
                                      c.LICENCE_COST licence_cost,
                                      m.DEMAND_TREND trend, m.SOURCE, m.UPDATED_ON
                               FROM MARKET_DATA m JOIN COST_DATA c ON m.NICHE=c.NICHE
                               WHERE m.NICHE=%s AND m.CITY=%s""", (q.niche, q.city))
    except Exception:
        return {"error": "Snowflake unavailable; using built-in estimates.", "confidence": 0}
    if not rows:
        return {"error": "Insufficient data: this city and niche combination is unavailable.", "confidence": 0}
    r = {k.lower(): (float(v) if isinstance(v, Decimal) else v) for k, v in rows[0].items()}
    insight = r.pop("insight", "")
    comp_count = r.pop("comp_count", None)
    comp_source = r.pop("comp_source", None)
    dyn_rows = sf_query("""SELECT DAYS_PER_MONTH days, RAMP_M1, RAMP_M2, RAMP_M3, AGGREGATOR_DRAG_PCT agg_drag, SEASONALITY, SOURCE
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
        }
    capex_rows = sf_query("""SELECT DEPOSIT, INTERIORS, EQUIPMENT, INVENTORY, TOTAL_SETUP, WORKING_CAP_2MO, SOURCE
                             FROM CAPEX_BREAKDOWN WHERE NICHE=%s""", (q.niche,))
    capex = None
    if capex_rows:
        cr = {k.lower(): (int(v) if isinstance(v, (Decimal, int, float)) else v) for k, v in capex_rows[0].items()}
        capex = cr
    m = {**r, "budget": q.budget}
    result = {name: scenario(m, dyn, s) for name, s in SCN.items()}
    src_entry = {"source": r["source"], "updated": str(r["updated_on"])}
    if is_locality:
        src_entry["locality"] = area
    resp = {"inputs": m, "scenarios": result, "confidence": 82 if is_locality else 70,
            "sources": [src_entry],
            "dynamics": dyn,
            "capex": capex,
            "locality_insight": insight,
            "competitor_estimate": int(comp_count) if comp_count is not None else None,
            "competitor_source": comp_source,
            "explanation": explain(result, q.lang)}
    try:
        sf_query("INSERT INTO SAVED_REPORTS (QUERY, RESULT) SELECT PARSE_JSON(%s), PARSE_JSON(%s)",
                 (q.model_dump_json(), json.dumps(resp, default=str)))
    except Exception:
        pass
    return resp


class ShopListingReq(BaseModel):
    city: str = "Jaipur"
    locality: str
    listing_type: str = "rent"
    title: str
    area_sqft: float = Field(0, ge=0)
    price_inr: float = Field(..., gt=0)
    deposit_inr: float = Field(0, ge=0)
    address: str = ""
    description: str = ""
    contact_phone: str
    owner_name: str = ""
    photos: list[str] = Field(default_factory=list)


def _normalize_indian_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        raise HTTPException(status_code=422, detail="Enter a valid 10-digit Indian mobile number.")
    return digits


def _external_property_links(city: str, locality: str) -> list[dict]:
    loc_clean = (locality or "").strip()
    query_text = f"shop {loc_clean} {city}".strip()
    slug = re.sub(r"[^a-z0-9]+", "-", f"{loc_clean} {city}".lower()).strip("-") or city.lower()
    return [
        {
            "portal": "OLX India",
            "url": f"https://www.olx.in/items/q-{quote_plus(query_text)}?category=1731",
            "note": "Commercial shops & offices",
        },
        {
            "portal": "99acres",
            "url": f"https://www.99acres.com/commercial-shops-for-rent-in-{slug}-ffid",
            "note": "Verified commercial rent & buy",
        },
        {
            "portal": "MagicBricks",
            "url": f"https://www.magicbricks.com/commercial-shops-for-rent-in-{slug}-pppfr",
            "note": "Commercial spaces & showrooms",
        },
        {
            "portal": "Housing.com",
            "url": f"https://housing.com/commercial/rent-shops-in-{slug}",
            "note": "Local owner & broker listings",
        },
    ]


_SHOP_FALLBACK_LOCK = threading.Lock()
_SHOP_FALLBACK_PATH = os.path.join(tempfile.gettempdir(), "venturax_shop_listings_v2.json")

def _sample_shop_svg(title: str, tag: str, accent: str = "#2563EB") -> str:
    import base64
    safe_t = re.sub(r"[<>&\"']", "", title)[:26]
    safe_g = re.sub(r"[<>&\"']", "", tag)[:18]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="#EFF6FF"/><stop offset="100%" stop-color="#DBEAFE"/>'
        f'</linearGradient></defs><rect width="640" height="360" fill="url(#g)"/>'
        f'<rect x="190" y="95" width="260" height="175" rx="14" fill="#fff" stroke="{accent}" stroke-width="5"/>'
        f'<path d="M175 110h290l-16-42H191z" fill="{accent}"/>'
        f'<rect x="225" y="142" width="110" height="82" rx="6" fill="#DBEAFE"/>'
        f'<rect x="355" y="142" width="62" height="128" rx="6" fill="#1E3A8A"/>'
        f'<rect x="28" y="24" width="185" height="34" rx="17" fill="{accent}"/>'
        f'<text x="120" y="46" fill="#fff" font-family="Arial,sans-serif" font-size="14" font-weight="bold" text-anchor="middle">{safe_g}</text>'
        f'<text x="320" y="318" fill="#0F172A" font-family="Arial,sans-serif" font-size="18" font-weight="bold" text-anchor="middle">{safe_t}</text>'
        f'</svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")

def _make_sample(sid, city, loc, ltype, title, sqft, price, dep, addr, desc, phone, owner):
    acc = "#DC2626" if ltype == "sale" else "#2563EB"
    badge = f"{loc.upper()} · {'SALE' if ltype == 'sale' else 'RENT'}"
    return {
        "id": sid, "city": city, "locality": loc, "listing_type": ltype, "title": title,
        "area_sqft": sqft, "price_inr": price, "deposit_inr": dep, "address": addr,
        "description": desc, "contact_phone": phone, "owner_name": owner,
        "photos": [_sample_shop_svg(title, badge, acc)],
        "source_tag": "SAMPLE_DEMO", "is_active": True, "created_at": "2026-12-21 10:00",
    }

_DEFAULT_SAMPLE_SHOPS = [
    _make_sample("smp_sang_rent1", "Jaipur", "Sanganer", "rent", "Ground-Floor Shop near Sanganer Stadium", 380, 22000, 44000, "Near Sanganer Stadium, Tonk Rd Link", "Shutter frontage, water line, ideal for cafe, kirana, medical or salon.", "9829000001", "Ramesh Agarwal (Sample)"),
    _make_sample("smp_sang_rent2", "Jaipur", "Sanganer", "rent", "Coaching Belt Shop · Pratap Nagar / Sanganer", 280, 17500, 35000, "Haldighati Marg Link, Sanganer", "High student footfall, inverter wiring ready, suitable for stationery or cloud kitchen.", "9829000004", "Mahesh Khandelwal (Sample)"),
    _make_sample("smp_sang_sale1", "Jaipur", "Sanganer", "sale", "Commercial Shop Unit for Sale · Sanganer Bazaar", 320, 3850000, 0, "Main Bazaar Lane, Sanganer", "Clear registry ground-floor shop inside dense daily-footfall market belt.", "9829000002", "Suresh Sharma (Sample)"),
    _make_sample("smp_sang_sale2", "Jaipur", "Sanganer", "sale", "Corner Showroom Shop for Sale · Muhana Road", 460, 5400000, 0, "New Sanganer / Muhana Link Rd", "Corner double-shutter commercial shop near new residential societies.", "9829000005", "Narendra Meena (Sample)"),
    _make_sample("smp_mans_rent1", "Jaipur", "Mansarovar", "rent", "Main Road Corner Shop near Shipra Path", 420, 32000, 64000, "Shipra Path, Mansarovar", "Glass facade ready, 3-phase power line, strong evening youth footfall.", "9829000003", "Vikram Jain (Sample)"),
    _make_sample("smp_mans_sale1", "Jaipur", "Mansarovar", "sale", "Commercial Shop for Sale · Madhyam Marg", 400, 6800000, 0, "Madhyam Marg, Mansarovar", "Prime high-street retail investment with active tenant demand.", "9829000006", "Anita Rathore (Sample)"),
    _make_sample("smp_malv_rent1", "Jaipur", "Malviya Nagar", "rent", "Boutique / Cafe Space near Gaurav Tower", 450, 42000, 84000, "GT Central Back Lane, Malviya Nagar", "High youth & family catchment, AC ducting provisioned.", "9829000007", "Karanveer Singh (Sample)"),
    _make_sample("smp_malv_sale1", "Jaipur", "Malviya Nagar", "sale", "Retail Shop for Sale · Sector 3 Market", 360, 7200000, 0, "Sector 3 Commercial Market, Malviya Nagar", "Freehold JDA-approved commercial booth in established sector market.", "9829000008", "Pradeep Bansal (Sample)"),
    _make_sample("smp_vais_rent1", "Jaipur", "Vaishali Nagar", "rent", "On-Road Retail Space · Amrapali Circle", 480, 48000, 96000, "Amrapali Marg, Vaishali Nagar", "Wide parking frontage, ideal for unisex salon, cafe or branded showroom.", "9829000009", "Deepak Choudhary (Sample)"),
    _make_sample("smp_vais_sale1", "Jaipur", "Vaishali Nagar", "sale", "Shop for Sale · Chitrakoot Scheme", 340, 6200000, 0, "Chitrakoot Marg, Vaishali Nagar", "Ground-floor commercial shop near high-density apartments.", "9829000010", "Pankaj Goyal (Sample)"),
    _make_sample("smp_raja_rent1", "Jaipur", "Raja Park", "rent", "Food & Retail Shop · Govind Marg", 300, 35000, 70000, "Near Panchwati Circle, Raja Park", "Iconic evening food & shopping street; ready counter setup.", "9829000011", "Harpreet Kaur (Sample)"),
    _make_sample("smp_jaga_rent1", "Jaipur", "Jagatpura", "rent", "New High-Street Shop · Mahal Road", 330, 21000, 42000, "Mahal Road, Jagatpura", "Fast-growing apartment & college crowd; low-deposit option available.", "9829000012", "Nitin Pareek (Sample)"),
    _make_sample("smp_csch_sale1", "Jaipur", "C-Scheme", "sale", "Prime Commercial Studio / Shop · C-Scheme", 520, 11500000, 0, "Subhash Marg Link, C-Scheme", "Posh corporate & cafe zone with high rental yield potential.", "9829000013", "Rajiv Mathur (Sample)"),
    _make_sample("smp_del_rent1", "Delhi", "Laxmi Nagar", "rent", "Metro-Adjacent Coaching Belt Shop · Laxmi Nagar", 300, 35000, 70000, "Vikas Marg Side Lane, Delhi", "Heavy student & commuter flow near metro gate; great for cafe/stationery.", "9811000001", "Amit Verma (Sample)"),
    _make_sample("smp_del_sale1", "Delhi", "Rohini", "sale", "Freehold Market Shop · Rohini Sector 7", 280, 5800000, 0, "Sector 7 Market, Rohini, Delhi", "Ground-floor DDA market shop with strong kirana/medical demand.", "9811000002", "Sanjay Gupta (Sample)"),
    _make_sample("smp_mum_rent1", "Mumbai", "Andheri West", "rent", "High-Street Retail Gala · Andheri West", 260, 62000, 180000, "Link Road Lane, Andheri West, Mumbai", "Dense working-professional & delivery catchment for cloud kitchen/salon.", "9820000001", "Rohan Kulkarni (Sample)"),
    _make_sample("smp_mum_sale1", "Mumbai", "Borivali West", "sale", "Commercial Shop Unit · Borivali West", 240, 9500000, 0, "SV Road Side, Borivali West, Mumbai", "Clear OC commercial unit near residential towers.", "9820000002", "Mehul Shah (Sample)"),
    _make_sample("smp_blr_rent1", "Bengaluru", "Indiranagar", "rent", "Commercial Space · 12th Main Side Lane", 350, 48000, 150000, "HAL 2nd Stage, Indiranagar, Bengaluru", "High specialty-coffee & boutique footfall; 3-phase power.", "9845000001", "Karthik Rao (Sample)"),
    _make_sample("smp_blr_sale1", "Bengaluru", "BTM Layout", "sale", "Commercial Shop Unit · BTM 2nd Stage", 320, 7800000, 0, "29th Main, BTM Layout, Bengaluru", "Steady IT/PG tenant demand, strong rental potential.", "9845000002", "Srinivas Murthy (Sample)"),
    _make_sample("smp_pun_rent1", "Pune", "Kothrud", "rent", "Corner Retail Shop · Paud Road", 340, 30000, 90000, "Paud Road, Kothrud, Pune", "Family + college crowd; ideal for medical, mobile or salon.", "9822000001", "Sneha Deshmukh (Sample)"),
    _make_sample("smp_ind_rent1", "Indore", "Vijay Nagar", "rent", "Commercial Shop · Scheme 54", 360, 26000, 52000, "AB Road Link, Vijay Nagar, Indore", "Bustling youth & corporate hub with wide parking.", "9826000001", "Gaurav Tiwari (Sample)"),
    _make_sample("smp_kot_rent1", "Kota", "Talwandi", "rent", "Coaching Zone Shop · Talwandi", 300, 19000, 38000, "Talwandi Main Circle, Kota", "Massive student hostel & coaching footfall all year.", "9829500001", "Manoj Vijay (Sample)"),
    _make_sample("smp_jod_rent1", "Jodhpur", "Sardarpura", "rent", "Market Frontage Shop · Sardarpura B Road", 350, 24000, 48000, "B Road, Sardarpura, Jodhpur", "Prime family shopping street in central Jodhpur.", "9829600001", "Bhawani Singh (Sample)"),
]

def _load_fallback_shops() -> list[dict]:
    if os.path.isfile(_SHOP_FALLBACK_PATH):
        try:
            with open(_SHOP_FALLBACK_PATH, encoding="utf-8") as fh:
                data = json.load(fh)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
    return [dict(x) for x in _DEFAULT_SAMPLE_SHOPS]

def _save_fallback_shops(rows: list[dict]) -> None:
    try:
        with open(_SHOP_FALLBACK_PATH, "w", encoding="utf-8") as fh:
            json.dump(rows, fh)
    except Exception:
        pass


@app.get("/shop-listings")
def get_shop_listings(
    city: str = Query("Jaipur"),
    locality: str = Query(""),
    listing_type: str = Query("all"),
):
    ltype = (listing_type or "all").strip().lower()
    if ltype not in ("all", "rent", "sale"):
        ltype = "all"
    loc_clean = (locality or "").strip()
    loc_low = loc_clean.lower()
    city_clean = (city or "Jaipur").strip() or "Jaipur"
    items = []
    storage = "snowflake"

    try:
        if not (os.environ.get("SNOWFLAKE_ACCOUNT") and os.environ.get("SNOWFLAKE_USER") and os.environ.get("SNOWFLAKE_PASSWORD")):
            raise RuntimeError("Snowflake env vars missing")
        sql = """SELECT ID, CITY, LOCALITY, LISTING_TYPE, TITLE, AREA_SQFT, PRICE_INR,
                        DEPOSIT_INR, ADDRESS, DESCRIPTION, CONTACT_PHONE, OWNER_NAME,
                        PHOTO_DATA, SOURCE_TAG, CREATED_AT
                 FROM SHOP_LISTINGS
                 WHERE IS_ACTIVE = TRUE AND LOWER(CITY) = LOWER(%s)"""
        params: list = [city_clean]
        if ltype in ("rent", "sale"):
            sql += " AND LOWER(LISTING_TYPE) = %s"
            params.append(ltype)
        sql += " ORDER BY CREATED_AT DESC LIMIT 40"
        rows = sf_query(sql, tuple(params))

        for row in rows:
            r = {k.lower(): (float(v) if isinstance(v, Decimal) else v) for k, v in row.items()}
            raw_photos = r.pop("photo_data", "") or "[]"
            try:
                parsed_photos = json.loads(raw_photos)
                photos = [p for p in parsed_photos if isinstance(p, str) and p.startswith("data:image/")] if isinstance(parsed_photos, list) else []
            except Exception:
                photos = []
            row_loc = str(r.get("locality") or "")
            is_match = bool(loc_low and (loc_low in row_loc.lower() or row_loc.lower() in loc_low))
            items.append({
                "id": r["id"], "city": r["city"], "locality": row_loc,
                "listing_type": str(r["listing_type"]).lower(), "title": r["title"],
                "area_sqft": int(r["area_sqft"] or 0), "price_inr": int(r["price_inr"] or 0),
                "deposit_inr": int(r["deposit_inr"] or 0), "address": r.get("address") or "",
                "description": r.get("description") or "", "contact_phone": r["contact_phone"],
                "owner_name": r.get("owner_name") or "", "photos": photos,
                "source_tag": r.get("source_tag") or "OWNER_LISTED",
                "locality_match": is_match, "created_at": str(r.get("created_at") or "")[:16],
            })
    except Exception:
        storage = "local_fallback"
        with _SHOP_FALLBACK_LOCK:
            fb_rows = _load_fallback_shops()
        for r in fb_rows:
            if not r.get("is_active", True):
                continue
            if str(r.get("city", "")).lower() != city_clean.lower():
                continue
            rt = str(r.get("listing_type", "rent")).lower()
            if ltype in ("rent", "sale") and rt != ltype:
                continue
            row_loc = str(r.get("locality") or "")
            is_match = bool(loc_low and (loc_low in row_loc.lower() or row_loc.lower() in loc_low))
            items.append({**r, "locality_match": is_match})

    items.sort(key=lambda x: (not x["locality_match"], x["source_tag"] == "SAMPLE_DEMO"))
    return {
        "city": city_clean,
        "locality": loc_clean,
        "listing_type": ltype,
        "storage": storage,
        "listings": items,
        "external_links": _external_property_links(city_clean, loc_clean),
    }


@app.post("/shop-listings")
def create_shop_listing(q: ShopListingReq):
    ltype = (q.listing_type or "").strip().lower()
    if ltype not in ("rent", "sale"):
        raise HTTPException(status_code=422, detail="Listing type must be 'rent' or 'sale'.")
    loc = (q.locality or "").strip()
    title = (q.title or "").strip()
    if len(loc) < 2 or len(title) < 3 or len(title) > 120:
        raise HTTPException(status_code=422, detail="Enter a valid locality and shop title (3–120 chars).")
    phone = _normalize_indian_phone(q.contact_phone)
    clean_photos = []
    for ph in (q.photos or [])[:2]:
        if isinstance(ph, str) and ph.startswith("data:image/") and len(ph) <= 380000:
            clean_photos.append(ph)
    new_id = "own_" + uuid.uuid4().hex[:10]
    city = (q.city or "Jaipur").strip() or "Jaipur"
    deposit = 0 if ltype == "sale" else int(q.deposit_inr or 0)
    entry = {
        "id": new_id, "city": city, "locality": loc, "listing_type": ltype,
        "title": title, "area_sqft": int(q.area_sqft or 0), "price_inr": int(q.price_inr),
        "deposit_inr": deposit, "address": (q.address or "").strip()[:200],
        "description": (q.description or "").strip()[:500], "contact_phone": phone,
        "owner_name": (q.owner_name or "").strip()[:80], "photos": clean_photos,
        "source_tag": "OWNER_LISTED", "is_active": True,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    try:
        if not (os.environ.get("SNOWFLAKE_ACCOUNT") and os.environ.get("SNOWFLAKE_USER") and os.environ.get("SNOWFLAKE_PASSWORD")):
            raise RuntimeError("Snowflake env vars missing")
        sf_query(
            """INSERT INTO SHOP_LISTINGS (
                 ID, CITY, LOCALITY, LISTING_TYPE, TITLE, AREA_SQFT, PRICE_INR, DEPOSIT_INR,
                 ADDRESS, DESCRIPTION, CONTACT_PHONE, OWNER_NAME, PHOTO_DATA, SOURCE_TAG, IS_ACTIVE
               ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'OWNER_LISTED', TRUE)""",
            (
                new_id, city, loc, ltype, title, int(q.area_sqft or 0), int(q.price_inr),
                deposit, entry["address"], entry["description"], phone,
                entry["owner_name"], json.dumps(clean_photos),
            ),
        )
    except Exception:
        with _SHOP_FALLBACK_LOCK:
            fb_rows = _load_fallback_shops()
            fb_rows.insert(0, entry)
            _save_fallback_shops(fb_rows)
    return {"ok": True, "id": new_id, "listing": entry}


@app.delete("/shop-listings/{listing_id}")
def delete_shop_listing(listing_id: str):
    clean_id = (listing_id or "").strip()
    if not clean_id or clean_id.startswith("smp_"):
        raise HTTPException(status_code=400, detail="Only owner-created listings can be removed here.")
    try:
        if not (os.environ.get("SNOWFLAKE_ACCOUNT") and os.environ.get("SNOWFLAKE_USER") and os.environ.get("SNOWFLAKE_PASSWORD")):
            raise RuntimeError("Snowflake env vars missing")
        sf_query("UPDATE SHOP_LISTINGS SET IS_ACTIVE = FALSE WHERE ID = %s", (clean_id,))
    except Exception:
        with _SHOP_FALLBACK_LOCK:
            fb_rows = _load_fallback_shops()
            for r in fb_rows:
                if r.get("id") == clean_id:
                    r["is_active"] = False
            _save_fallback_shops(fb_rows)
    return {"ok": True, "id": clean_id}
