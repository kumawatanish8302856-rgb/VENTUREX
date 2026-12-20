"""VENTURAX backend. Run: uvicorn main:app --reload
Env: SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD, GEMINI_API_KEY (optional), GEMINI_MODEL
Financial inputs may be illustrative estimates; AI only explains the supplied numbers.
"""
import os, json, httpx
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

def scenario(m, c, s):
    out, cum, pay = [], -m["budget"], None
    for mo in range(1, 61):
        ramp = RAMP[mo-1] if mo <= 3 else 1
        rev = m["cust"] * s["c"] * ramp * m["ticket"] * s["t"] * DAYS
        net = rev * (m["margin"]/100 + s["m"]) - (m["rent"] * s["r"] + m["staff"] + m["other"])
        cum += net
        if pay is None and cum >= 0: pay = mo
    return {"monthly_net": round(net), "payback_months": pay}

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
    rows = sf_query("""SELECT m.AVG_CUSTOMERS_PER_DAY cust, m.AVG_TICKET ticket, m.AVG_MARGIN_PCT margin,
                              m.AVG_RENT rent, c.AVG_STAFF_COST staff, c.OTHER_MONTHLY other, c.SETUP_COST setup,
                              m.SOURCE, m.UPDATED_ON
                       FROM MARKET_DATA m JOIN COST_DATA c ON m.NICHE=c.NICHE
                       WHERE m.NICHE=%s AND m.CITY=%s""", (q.niche, q.city))
    if not rows:
        return {"error": "Insufficient data: this city and niche combination is unavailable.", "confidence": 0}
    r = {k.lower(): (float(v) if isinstance(v, Decimal) else v) for k, v in rows[0].items()}
    m = {**r, "budget": q.budget}
    result = {name: scenario(m, None, s) for name, s in SCN.items()}
    resp = {"inputs": m, "scenarios": result, "confidence": 70,
            "sources": [{"source": r["source"], "updated": str(r["updated_on"])}],
            "explanation": explain(result, q.lang)}
    sf_query("INSERT INTO SAVED_REPORTS (QUERY, RESULT) SELECT PARSE_JSON(%s), PARSE_JSON(%s)",
             (q.model_dump_json(), json.dumps(resp, default=str)))
    return resp
