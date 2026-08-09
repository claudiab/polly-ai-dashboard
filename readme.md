# Hydro Portal

A learning project for the **CopilotKit (v2) + React + Python (LangGraph)** stack:
a client-facing portal for a mobile hydrostatic (underwater weighing) body
composition testing business. Clients view their test history and talk to an AI
copilot about their results.

## Architecture

```
Browser (React dashboard)
   |
Next.js app (:3000)
  - Dashboard UI (client picker, Recharts charts, test history)
  - CopilotKit provider + chat sidebar
  - /api/copilotkit  (CopilotKit v2 runtime, Hono catch-all route)
   |  rewrites (/api/data/*)   \  AG-UI protocol (server-to-server)
   v                            v
FastAPI (Python, :8123)
  - REST: /health, /api/clients, /api/clients/{id}, /api/clients/{id}/tests,
          /api/norms, /api/usage   (SQLite mock data + LLM spend metering)
  - /agent         LangGraph chat agent (context, frontend tools, generative UI)
  - /report-agent  LangGraph report pipeline (CoAgent shared-state streaming)
```

## CopilotKit v2 features exercised

| Feature | Where |
|---|---|
| `useAgentContext` — chat over the selected client's data | `src/hooks/use-copilot-integration.ts` |
| `useFrontendTool` — AI drives the UI (`set_chart_metric`, `set_date_range`, `highlight_test`) | `src/hooks/use-copilot-integration.ts` |
| `useRenderTool` — generative UI in chat (`show_test_card`, `show_trend_mini_chart`) | `src/hooks/use-copilot-integration.ts` + `agent/src/tools.py` |
| `useAgent` — CoAgent shared state streamed per graph node | `src/components/report-panel.tsx` + `agent/src/report_agent.py` |
| `useHumanInTheLoop` — goal confirmation gate before planning | `src/components/goal-planner-ui.tsx` + `agent/src/goals.py` |

Client workflows: progress report (streamed pipeline), goal planner (HITL
confirm → milestone plan paced by the client's own rate), results explainer
(equation-chain card from real weighing numbers), retest advisor (cadence +
progress-rate recommendation).

## Running it

```bash
npm install            # then: cd agent && uv sync
npm run seed           # deterministic mock DB (10 clients, physics-consistent tests)
npm run dev            # Next (:3000) + FastAPI (:8123) via concurrently
```

Copy `.env.example` to `.env`. Model selection via `MODEL_ID`:

- `fake` — no API key needed; a scripted model exercises every wire path
  (chat, tool calls, generative UI, report pipeline) with canned output.
- `gemini-2.5-flash` — real answers; needs `GOOGLE_API_KEY` (Google AI Studio).
- `claude-*` — needs `ANTHROPIC_API_KEY` and `uv add langchain-anthropic`.

## Cost controls

Groundwork for running against real customers on a subscription:

- **Usage metering** — every LLM call writes a `usage_log` row (tokens, model,
  feature, client) via a callback attached in `agent/src/llm.py`. Inspect with
  `GET /api/usage` (or `?day=YYYY-MM-DD`).
- **Report cache** — reports are cached on `(client_id, latest_test_id)`
  (`agent/src/report_cache.py`): a client's report can only change when a new
  test lands, so the 5-LLM-call pipeline runs at most once per test. The
  Regenerate button forces a bypass.
- **Daily cap** — `agent/src/limits.py` middleware refuses agent requests with
  429 once a client exceeds `DAILY_TOKEN_CAP` tokens in a UTC day (abuse /
  runaway-loop protection; 0 disables).
- **Trimmed context** — only the latest 5 tests ride along in full detail on
  each chat request; older tests are condensed to id/date/BF%/lean mass.

## Tests

```bash
npm run test:agent     # trend math, norm classification, seed physics round-trip
npm run build          # Next production build + type check
```

## Mock data

`agent/src/seed.py` generates physically consistent hydrostatic data: each
client follows a body-fat trajectory archetype, and underwater weight is
back-computed via the Siri equation (`Db = 495/(BF%+450)`) and the hydrostatic
equation (`Db = Wa / ((Wa−Ww)/Dw − RV)`), so recomputing BF% from the raw
weighing numbers reproduces the stored values (see `tests/test_seed_physics.py`).
