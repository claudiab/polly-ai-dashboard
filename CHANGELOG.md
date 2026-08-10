# Changelog

All notable changes to Hydro Portal are documented here.
Versions follow the 4-digit `MAJOR.MINOR.PATCH.MICRO` scheme.

## [0.1.0.0] - 2026-08-08

### Added
- Client-facing dashboard for hydrostatic body composition results: client
  picker, stat tiles, Recharts metric chart with norm bands and test
  highlighting, and full test history table.
- AI copilot (CopilotKit v2 + LangGraph + Gemini): chat grounded in the
  selected client's data, AI-driven chart control (metric, date range,
  highlight), and generative UI cards in chat (test card, trend sparkline).
- Client workflows: streamed progress report (5-section CoAgent pipeline with
  live step indicator), goal planner with human-in-the-loop target
  confirmation and milestone pacing from the client's own rate, results
  explainer (step-by-step weighing equation card), and retest advisor.
- Physics-consistent mock data: 10 clients / 62 tests seeded deterministically
  so recomputing body fat from raw weighing numbers reproduces stored values;
  fresh checkouts auto-seed on startup.
- Cost controls for real-customer rollout: per-call LLM usage metering with a
  `GET /api/usage` summary endpoint, report caching keyed on the client's
  latest test (a report is generated at most once per test), a per-client
  daily token cap (429 with Retry-After; unattributed requests draw a shared
  capped bucket), and a trimmed per-request context payload.
- Offline mode: `MODEL_ID=fake` runs a scripted model exercising every wire
  path with no API key; Claude models swappable via env.

### Changed
- Backend binds to localhost only; client email is excluded from state
  streamed to the browser; agent tools are scoped to the attributed client
  and validate goal targets and metrics.

### Fixed
- Report pipeline errors cleanly on missing/empty test history instead of
  narrating fabricated numbers; retest cadence uses a true median; the report
  panel no longer shows one client's report after switching to another.
