# TODOS

Deferred items from the v0.1.0.0 pre-landing review (7 specialist reviewers +
adversarial + Codex). Priorities: P0 blocker → P4 nice-to-have.

## Frontend

### Add a JS test framework (vitest + @testing-library/react)
**Priority:** P2
The frontend has zero automated tests; context-payload slicing, stale-response
guards, and tool handlers are pure enough to unit test. All 8 user flows are
currently E2E-only gaps in the coverage audit.

### Surface backend errors in the UI
**Priority:** P2
`use-client-data.ts` hooks swallow fetch failures with `.catch(console.error)`
— backend down renders a silently empty dashboard. Track error state per hook
and show it.

### Render the 429 daily-budget message in chat and report panel
**Priority:** P2
The cap middleware returns a friendly JSON detail with Retry-After, but no
frontend code handles a 429 — the user-facing budget explanation is dead
contract surface.

### Shared helpers: date formatter, fetch hook, tool-result card
**Priority:** P3
`new Date(iso + "T00:00:00").toLocaleDateString(...)` is repeated 7 times
across 6 files; three data hooks repeat the same ~10-line fetch pattern; three
tool cards copy-paste the parse-with-fallback wrapper. Extract
`formatTestDate`, `useFetch<T>`, and `ToolResultCard<T>`.

### monthsAgoIso mixes local time and UTC
**Priority:** P4
`page.tsx` computes range presets with local `setMonth` then
`toISOString()` — off-by-one-day boundaries near midnight.

## Agent backend

### Persistent LangGraph checkpointer
**Priority:** P3
Both graphs use `MemorySaver` — unbounded in-process growth on a long-lived
server. Swap to SqliteSaver or add TTL eviction before real-customer scale.

### Per-feature model routing
**Priority:** P3
`get_chat_model()` takes a feature tag but always uses the global `MODEL_ID`;
report sections could run on a cheaper tier than interactive chat.

### Metering durability under concurrency
**Priority:** P4
`usage.log_usage` opens a connection per call; under sustained concurrent
writes a locked DB drops the row silently (LangChain swallows callback
errors). Consider WAL mode or a single writer.

### Body-volume helper in physics.py
**Priority:** P4
`show_measurement_breakdown` recomputes body volume inline, duplicating the
formula inside `body_density_from_weighing`.

## Completed
