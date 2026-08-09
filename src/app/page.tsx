"use client";

import { CopilotKit, CopilotSidebar } from "@copilotkit/react-core/v2";
import "@copilotkit/react-core/v2/styles.css";
import { useMemo, useState } from "react";
import { ClientPicker } from "@/components/client-picker";
import { ReportPanel } from "@/components/report-panel";
import { MetricChart } from "@/components/metric-chart";
import { TestHistoryTable } from "@/components/test-history-table";
import { useClients, useClientTests, useNormBand } from "@/hooks/use-client-data";
import { useCopilotIntegration } from "@/hooks/use-copilot-integration";
import { METRICS, type DateRange, type Metric } from "@/lib/types";

const RANGE_PRESETS: { label: string; months: number | null }[] = [
  { label: "All", months: null },
  { label: "12 mo", months: 12 },
  { label: "6 mo", months: 6 },
  { label: "3 mo", months: 3 },
];

function monthsAgoIso(months: number): string {
  const d = new Date();
  d.setMonth(d.getMonth() - months);
  return d.toISOString().slice(0, 10);
}

export default function Page() {
  return (
    // useSingleEndpoint={false}: the compat wrapper defaults to the legacy
    // single-endpoint transport; our runtime route serves the v2 REST surface.
    <CopilotKit runtimeUrl="/api/copilotkit" agent="default" useSingleEndpoint={false}>
      <Dashboard />
    </CopilotKit>
  );
}

function Dashboard() {
  const clients = useClients();
  const [selectedClientId, setSelectedClientId] = useState<number | null>(null);
  const [metric, setMetric] = useState<Metric>("body_fat_pct");
  const [dateRange, setDateRange] = useState<DateRange>({ from: null, to: null });
  const [highlightTestId, setHighlightTestId] = useState<number | null>(null);

  const client = useMemo(
    () => clients.find((c) => c.id === selectedClientId) ?? null,
    [clients, selectedClientId],
  );
  const tests = useClientTests(selectedClientId);
  const normBand = useNormBand(client);

  useCopilotIntegration({
    client,
    tests,
    normBand,
    metric,
    dateRange,
    setMetric,
    setDateRange,
    setHighlightTestId,
  });

  const latest = tests.at(-1);
  const first = tests[0];

  return (
    <div className="mx-auto max-w-5xl px-6 py-8">
      <CopilotSidebar
        labels={{
          modalHeaderTitle: "Your results assistant",
          welcomeMessageText: "Hi! Ask me anything about your body composition results.",
        }}
      />
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Hydro Portal</h1>
          <p className="text-sm text-[var(--viz-muted)]">
            Your hydrostatic body composition results
          </p>
        </div>
        <ClientPicker
          clients={clients}
          selectedId={selectedClientId}
          onSelect={(id) => {
            setSelectedClientId(id);
            setHighlightTestId(null);
          }}
        />
      </header>

      {client && latest && first ? (
        <main className="mt-8 space-y-6">
          <section className="grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatTile label="Latest body fat" value={`${latest.body_fat_pct.toFixed(1)}%`} />
            <StatTile
              label="Change since first test"
              value={`${(latest.body_fat_pct - first.body_fat_pct).toFixed(1)} pts`}
            />
            <StatTile label="Lean mass" value={`${latest.lean_mass_kg.toFixed(1)} kg`} />
            <StatTile label="Tests on file" value={String(tests.length)} />
          </section>

          <section>
            <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-1">
                {(Object.keys(METRICS) as Metric[]).map((m) => (
                  <button
                    key={m}
                    onClick={() => setMetric(m)}
                    className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                      metric === m
                        ? "bg-foreground text-background"
                        : "text-[var(--viz-text-secondary)] hover:bg-black/5 dark:hover:bg-white/10"
                    }`}
                  >
                    {METRICS[m].label}
                  </button>
                ))}
              </div>
              <div className="flex gap-1">
                {RANGE_PRESETS.map((r) => {
                  const active =
                    (r.months === null && dateRange.from === null) ||
                    (r.months !== null && dateRange.from === monthsAgoIso(r.months));
                  return (
                    <button
                      key={r.label}
                      onClick={() =>
                        setDateRange({ from: r.months ? monthsAgoIso(r.months) : null, to: null })
                      }
                      className={`rounded-md px-2.5 py-1.5 text-xs transition-colors ${
                        active
                          ? "bg-black/10 font-medium dark:bg-white/15"
                          : "text-[var(--viz-muted)] hover:bg-black/5 dark:hover:bg-white/10"
                      }`}
                    >
                      {r.label}
                    </button>
                  );
                })}
              </div>
            </div>
            <MetricChart
              tests={tests}
              metric={metric}
              dateRange={dateRange}
              highlightTestId={highlightTestId}
              normBand={normBand}
            />
          </section>

          <section>
            <ReportPanel clientId={client.id} />
          </section>

          <section>
            <h2 className="mb-3 text-sm font-medium text-[var(--viz-text-secondary)]">
              Test history
            </h2>
            <TestHistoryTable tests={tests} highlightTestId={highlightTestId} />
          </section>
        </main>
      ) : (
        <div className="mt-24 text-center text-sm text-[var(--viz-muted)]">
          Select a client above to view their results.
        </div>
      )}
    </div>
  );
}

function StatTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border border-black/10 bg-[var(--viz-surface)] px-4 py-3 dark:border-white/10">
      <div className="text-xs text-[var(--viz-muted)]">{label}</div>
      <div className="mt-1 text-lg font-semibold">{value}</div>
    </div>
  );
}
