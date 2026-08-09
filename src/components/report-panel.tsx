"use client";

import { useAgent, UseAgentUpdate } from "@copilotkit/react-core/v2";
import type { ReportAgentState, ReportPhase } from "@/lib/types";

const STEPS: { phase: ReportPhase; label: string }[] = [
  { phase: "fetching", label: "Fetching history" },
  { phase: "computing", label: "Computing trends" },
  { phase: "comparing", label: "Comparing to norms" },
  { phase: "writing", label: "Writing report" },
  { phase: "done", label: "Done" },
];

/** Drives the report_agent CoAgent and renders its streamed state:
 *  the phase indicator advances and sections appear as each graph node runs. */
export function ReportPanel({ clientId }: { clientId: number }) {
  const { agent, isReady } = useAgent({
    agentId: "report_agent",
    updates: [UseAgentUpdate.OnStateChanged, UseAgentUpdate.OnRunStatusChanged],
  });
  const state = (agent.state ?? {}) as ReportAgentState;
  // The agent state is shared across the app — after a client switch it still
  // holds the PREVIOUS client's report. Render (and cache-bypass) only state
  // that belongs to the currently selected client.
  const stateIsForClient = state.client_id === clientId;
  const phase = stateIsForClient ? (state.phase ?? "idle") : "idle";
  const sections = stateIsForClient ? (state.report?.sections ?? []) : [];
  const running = phase !== "idle" && phase !== "done" && phase !== "error";
  const currentIdx = STEPS.findIndex((s) => s.phase === phase);

  const generate = () => {
    // Shared-state write from the app -> agent, then a run; the graph reads
    // client_id from state and streams every node's updates back here.
    agent.setState({
      client_id: clientId,
      // First click serves the cached report if one exists for the client's
      // latest test; an explicit "Regenerate" bypasses the cache.
      force: sections.length > 0,
      phase: "fetching",
      trends: {},
      norms_comparison: {},
      report: { sections: [] },
    });
    void agent.runAgent();
  };

  return (
    <div className="rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 dark:border-white/10">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-medium">Progress report</h2>
          <p className="text-xs text-[var(--viz-muted)]">
            A step-by-step AI analysis of your full test history.
          </p>
        </div>
        <button
          onClick={generate}
          disabled={!isReady || running}
          className="rounded-md bg-foreground px-3 py-1.5 text-xs font-medium text-background transition-opacity hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-40"
        >
          {running ? "Generating…" : sections.length > 0 ? "Regenerate" : "Generate report"}
        </button>
      </div>

      {phase !== "idle" && (
        <ol className="mt-4 flex flex-wrap gap-2 text-xs">
          {STEPS.map((step, i) => {
            const status =
              phase === "error" ? "error" : i < currentIdx ? "done" : i === currentIdx ? "active" : "todo";
            return (
              <li
                key={step.phase}
                className={`rounded-full border px-2.5 py-1 ${
                  status === "done"
                    ? "border-transparent bg-black/5 text-[var(--viz-text-secondary)] dark:bg-white/10"
                    : status === "active"
                      ? "border-[var(--viz-series-1)] font-medium text-[var(--viz-series-1)]"
                      : "border-black/10 text-[var(--viz-muted)] dark:border-white/10"
                }`}
              >
                {status === "done" ? "✓ " : ""}
                {step.label}
              </li>
            );
          })}
        </ol>
      )}

      {phase === "error" && (
        <p className="mt-3 text-sm text-[var(--viz-muted)]">
          Couldn&apos;t generate the report — is a client selected?
        </p>
      )}

      {sections.length > 0 && (
        <div className="mt-4 max-w-[65ch] space-y-4">
          {sections.map((s) => (
            <section key={s.title}>
              <h3 className="text-sm font-semibold">{s.title}</h3>
              <p className="mt-1 text-sm leading-relaxed text-[var(--viz-text-secondary)]">
                {s.content}
              </p>
            </section>
          ))}
          {state.report?.generated_on && (
            <p className="text-xs text-[var(--viz-muted)]">
              Generated {state.report.generated_on}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
