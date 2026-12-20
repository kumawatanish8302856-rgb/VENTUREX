"""VENTURAX backend. Run: uvicorn main:app --reload
Env: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, GEMINI_API_KEY (optional), GEMINI_MODEL
Financial inputs may be illustrative estimates; AI only explains the supplied numbers.
"""
import os, json, httpx
from datetime import datetime
from decimal import Decimal
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

app = FastAPI(title="VENTURAX AI")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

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

def explain(summary: dict, lang: str = "en") -> str:
    language_instruction = "Explain in clear Hindi." if lang == "hi" else "Explain in clear English."
    prompt = (language_instruction +
              " This is for a small shopkeeper. Use ONLY these numbers, never invent any:\n" +
              json.dumps(summary))

    gemini_key = os.environ.get("GEMINI_API_KEY")
    if gemini_key:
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
            pass

    return "AI temporarily unavailable. Showing data-only results from Snowflake and the calculation engine."

@app.get("/")
def home():
    return FileResponse(os.path.join(os.path.dirname(__file__), "index.html"))

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/analyze")
def analyze(q: Req):
    area = (q.area or "").strip()
    rows = []
    is_locality = False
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
    sf_query("INSERT INTO SAVED_REPORTS (QUERY, RESULT) SELECT PARSE_JSON(%s), PARSE_JSON(%s)",
             (q.model_dump_json(), json.dumps(resp, default=str)))
    return resp
