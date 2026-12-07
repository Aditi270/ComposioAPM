"""OAuth Brief web app: routes, app lookup, and a small in-memory job runner."""

import asyncio
import re
import time
import uuid
from collections import defaultdict, deque
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import store
from app.investigate import InvestigationError, investigate, lookup_keys, name_key, parse_query
from app.seed import GUIDES, RESEARCHED

ROOT = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))
app = FastAPI(title="OAuth Brief")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")

JOB_TIMEOUT = 150          # seconds for one whole investigation
MAX_RUNNING = 3            # concurrent investigations for the whole demo
PER_IP_PER_HOUR = 6        # new investigations per client address

LIBRARY = {guide["slug"]: guide for guide in GUIDES}
# Library aliases: a domain alias matches a host, anything else matches a normalized name.
LIBRARY_KEYS = {
    (alias.lower().removeprefix("www.") if "." in alias else name_key(alias)): guide["slug"]
    for guide in GUIDES
    for alias in guide["aliases"]
}
JOBS: dict[str, dict] = {}
RUNNING: dict[str, str] = {}          # lookup key -> running job id
TASKS: set[asyncio.Task] = set()
RECENT: dict[str, deque] = defaultdict(deque)


def get_guide(slug: str):
    return LIBRARY.get(slug) or store.load_guide(slug)


def find_existing(keys: list[str]):
    for key in keys:
        slug = LIBRARY_KEYS.get(key) or store.find_slug(key)
        if slug:
            return slug
    return None


def slug_for(name: str, keys: list[str]) -> str:
    """Reuse the slug of an earlier run for the same app; never collide with a library slug."""
    for key in keys:
        existing = store.find_slug(key)
        if existing and existing not in LIBRARY:
            return existing
    base = (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "app")[:48]
    slug, n = base, 2
    while slug in LIBRARY or store.load_guide(slug):
        slug, n = f"{base}-{n}", n + 1
    return slug


def home_with_error(request: Request, message: str, status: int):
    return templates.TemplateResponse(
        request, "home.html",
        {"guides": GUIDES, "generated": store.list_generated(), "error": message},
        status_code=status,
    )


def rate_limited(client: str) -> bool:
    now, window = time.time(), RECENT[client]
    while window and now - window[0] > 3600:
        window.popleft()
    if len(window) >= PER_IP_PER_HOUR:
        return True
    window.append(now)
    return False


def start_job(query: str, keys: list[str]) -> str:
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"status": "running", "log": [], "slug": None, "error": None, "query": query, "started": time.time()}
    for key in keys:
        RUNNING[key] = job_id

    async def progress(message: str):
        JOBS[job_id]["log"].append(message)

    async def run():
        job = JOBS[job_id]
        try:
            guide = await asyncio.wait_for(investigate(query, progress), timeout=JOB_TIMEOUT)
            all_keys = list(dict.fromkeys(keys + lookup_keys(guide["name"], guide["website"])))
            guide["slug"] = slug_for(guide["name"], all_keys)
            store.save_guide(guide, all_keys)
            job.update(status="done", slug=guide["slug"])
            job["log"].append("Saved the guide." if guide["status"] == "complete" else "Saved as an incomplete investigation.")
        except asyncio.TimeoutError:
            job.update(status="error", error=f"The investigation hit its {JOB_TIMEOUT}-second limit and was stopped. Nothing was saved.")
        except InvestigationError as exc:
            job.update(status="error", error=str(exc))
        except Exception as exc:  # noqa: BLE001 - keep the demo page readable
            job.update(status="error", error=f"The investigation failed unexpectedly ({type(exc).__name__}). Nothing was saved.")
        finally:
            for key in keys:
                RUNNING.pop(key, None)

    task = asyncio.create_task(run())
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)
    for old_id in [j for j, job in JOBS.items() if time.time() - job["started"] > 3600]:
        JOBS.pop(old_id, None)
    return job_id


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {"guides": GUIDES, "generated": store.list_generated()})


@app.post("/investigate")
async def lookup(request: Request, query: str = Form(""), force: str = Form("")):
    """Open a matching guide if one exists; otherwise start (or rejoin) a live investigation."""
    try:
        name, website = parse_query(query)
    except InvestigationError as exc:
        return home_with_error(request, str(exc), 400)
    keys = lookup_keys(name, website)
    existing = find_existing(keys)
    if existing and not (force and existing not in LIBRARY):
        return RedirectResponse(f"/guide/{existing}", status_code=303)
    running = next((RUNNING[k] for k in keys if k in RUNNING), None)
    if running:
        return RedirectResponse(f"/run/{running}", status_code=303)
    if sum(1 for job in JOBS.values() if job["status"] == "running") >= MAX_RUNNING:
        return home_with_error(request, "Several investigations are already running. Try again in a minute.", 429)
    if rate_limited(request.client.host if request.client else "unknown"):
        return home_with_error(request, f"This demo allows {PER_IP_PER_HOUR} new investigations per hour.", 429)
    return RedirectResponse(f"/run/{start_job(query.strip(), keys)}", status_code=303)


@app.get("/run/{job_id}", response_class=HTMLResponse)
def run_page(request: Request, job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown or expired investigation.")
    return templates.TemplateResponse(request, "run.html", {"job_id": job_id, "query": job["query"]})


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Unknown job.")
    return JSONResponse({k: job[k] for k in ("status", "log", "slug", "error")})


@app.get("/guide/{slug}", response_class=HTMLResponse)
def guide_page(request: Request, slug: str):
    guide = get_guide(slug)
    if not guide:
        raise HTTPException(status_code=404, detail="No guide for that app yet.")
    return templates.TemplateResponse(request, "guide.html", {"guide": guide})


@app.get("/method", response_class=HTMLResponse)
def method_page(request: Request):
    return templates.TemplateResponse(request, "method.html", {"researched": RESEARCHED})
