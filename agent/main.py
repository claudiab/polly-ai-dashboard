"""FastAPI app: REST data endpoints (+ the AG-UI agent mount, added in Phase 1).

Run: uv run main.py   (serves on :8123)
"""

from pathlib import Path

from dotenv import load_dotenv

# Env must be loaded before any module that constructs the chat model at import time.
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from ag_ui_langgraph import add_langgraph_fastapi_endpoint  # noqa: E402
from copilotkit import LangGraphAGUIAgent  # noqa: E402
from fastapi import FastAPI, HTTPException  # noqa: E402

from src import db, usage  # noqa: E402
from src.agent import graph  # noqa: E402
from src.limits import DailyCapMiddleware  # noqa: E402
from src.report_agent import report_graph  # noqa: E402

# A fresh checkout has no database (hydro.db is gitignored) — seed it so the
# API doesn't 500 with "no such table" on first run.
if not db.DB_PATH.exists():
    from src.seed import seed  # noqa: E402

    seed()

app = FastAPI(title="Hydro Portal API")
app.add_middleware(DailyCapMiddleware)

add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="default",
        description="Body-composition assistant for hydrostatic test clients.",
        graph=graph,
    ),
    path="/agent",
)

add_langgraph_fastapi_endpoint(
    app=app,
    agent=LangGraphAGUIAgent(
        name="report_agent",
        description="Generates a structured progress report, streaming state per pipeline step.",
        graph=report_graph,
    ),
    path="/report-agent",
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/clients")
def list_clients() -> list[dict]:
    return db.get_clients()


@app.get("/api/clients/{client_id}")
def get_client(client_id: int) -> dict:
    client = db.get_client(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="client not found")
    return client


@app.get("/api/clients/{client_id}/tests")
def get_tests(client_id: int) -> list[dict]:
    if db.get_client(client_id) is None:
        raise HTTPException(status_code=404, detail="client not found")
    return db.get_tests(client_id)


@app.get("/api/usage")
def usage_summary(day: str | None = None) -> dict:
    """LLM spend for a UTC day (default today): totals + per-feature/per-client."""
    return usage.summary(day)


@app.get("/api/norms")
def get_norms(sex: str, age: int) -> dict:
    band = db.get_norm_band(sex.upper(), age)
    if band is None:
        raise HTTPException(status_code=404, detail="no norm band for that sex/age")
    return band


if __name__ == "__main__":
    import uvicorn

    # Localhost only: the Next.js rewrite proxy is the sole intended consumer,
    # and this API is unauthenticated by design.
    uvicorn.run("main:app", host="127.0.0.1", port=8123, reload=True)
