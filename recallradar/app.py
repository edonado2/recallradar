"""Web UI and JSON API."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .allergens import ALLERGENS
from .db import connect, get_profile, save_profile, seed
from .match import matching_recalls

ROOT = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(_: FastAPI):
    con = connect()
    seed(con)
    con.close()
    yield


app = FastAPI(title="RecallRadar", version="0.1.0", lifespan=lifespan)
templates = Jinja2Templates(directory=str(ROOT / "templates"))
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


def all_recalls() -> list[dict]:
    con = connect()
    try:
        return [dict(row) for row in con.execute(
            "SELECT * FROM recalls ORDER BY recall_initiation_date DESC"
        )]
    finally:
        con.close()


def filter_recalls(
    rows: list[dict], q: str = "", allergen: str = "", state: str = ""
) -> list[dict]:
    result = rows
    if q:
        needle = q.lower()
        result = [r for r in result if needle in (
            f'{r.get("product_description", "")} {r.get("recalling_firm", "")}'
        ).lower()]
    if allergen:
        result = [r for r in result if allergen in r.get("allergens", "").split(",")]
    if state:
        state = state.upper()
        result = [r for r in result if state in (
            f'{r.get("state", "")} {r.get("distribution_pattern", "")}'
        ).upper()]
    return result


@app.get("/")
def home(request: Request, q: str = "", allergen: str = "", state: str = ""):
    rows = filter_recalls(all_recalls(), q, allergen, state)
    return templates.TemplateResponse(request=request, name="index.html", context={
        "recalls": rows[:100], "total": len(rows), "q": q,
        "allergen": allergen, "state": state, "allergens": ALLERGENS,
    })


@app.get("/recalls")
def api_recalls(q: str = "", allergen: str = "", state: str = "", limit: int = 50):
    rows = filter_recalls(all_recalls(), q, allergen, state)
    return {"count": len(rows), "results": rows[:min(limit, 500)]}


@app.get("/recalls/{recall_number}")
def api_recall(recall_number: str):
    for row in all_recalls():
        if row["recall_number"] == recall_number:
            return row
    return JSONResponse({"detail": "Recall not found"}, status_code=404)


@app.get("/profile")
def profile_page(request: Request, profile: str = "demo", saved: int = 0):
    con = connect()
    current = get_profile(con, profile)
    con.close()
    return templates.TemplateResponse(request=request, name="profile.html", context={
        "allergens": ALLERGENS, "profile": current, "saved": saved,
    })


@app.post("/profile")
def profile_save(
    name: str = Form("My profile"),
    allergens: list[str] = Form(default=[]),
    keywords: str = Form(""),
    state: str = Form(""),
    email: str = Form(""),
):
    con = connect()
    save_profile(con, {
        "id": "demo", "name": name, "allergens": allergens,
        "keywords": [k.strip() for k in keywords.split(",") if k.strip()],
        "state": state.strip().upper(), "email": email.strip(),
    })
    con.close()
    return RedirectResponse("/alerts", status_code=303)


@app.get("/alerts")
def alerts_page(request: Request, profile: str = "demo"):
    con = connect()
    current = get_profile(con, profile)
    rows = [dict(r) for r in con.execute("SELECT * FROM recalls")]
    con.close()
    if current is None:
        return RedirectResponse("/profile", status_code=303)
    return templates.TemplateResponse(request=request, name="alerts.html", context={
        "profile": current, "alerts": matching_recalls(rows, current),
    })


@app.get("/api/alerts")
def api_alerts(profile: str = "demo"):
    con = connect()
    current = get_profile(con, profile)
    rows = [dict(r) for r in con.execute("SELECT * FROM recalls")]
    con.close()
    if current is None:
        return JSONResponse({"detail": "Profile not found"}, status_code=404)
    alerts = matching_recalls(rows, current)
    return {"profile": current["name"], "count": len(alerts), "alerts": alerts}
