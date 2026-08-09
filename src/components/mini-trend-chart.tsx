"use client";

import { Line, LineChart, ResponsiveContainer, Tooltip } from "recharts";
import { METRICS, type HydroTest, type Metric } from "@/lib/types";

/** In-chat sparkline: one metric across the client's test history. */
export function MiniTrendChart({ tests, metric }: { tests: HydroTest[]; metric: Metric }) {
  if (tests.length === 0) return null;
  const { label, unit } = METRICS[metric];
  const latest = tests[tests.length - 1][metric];
  const first = tests[0][metric];
  const delta = latest - first;
  return (
    <div className="my-2 max-w-xs rounded-lg border border-black/10 bg-[var(--viz-surface)] p-3 dark:border-white/10">
      <div className="flex items-baseline justify-between gap-2">
        <span className="text-xs text-[var(--viz-muted)]">{label}</span>
        <span className="text-sm font-semibold tabular-nums">
          {latest.toFixed(1)} {unit}
          <span className="ml-1.5 text-xs font-normal text-[var(--viz-text-secondary)]">
            {delta >= 0 ? "+" : ""}
            {delta.toFixed(1)} since first test
          </span>
        </span>
      </div>
      <div className="mt-2 h-14">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={tests} margin={{ top: 4, right: 4, bottom: 4, left: 4 }}>
            <Tooltip
              formatter={(v) => [`${Number(v).toFixed(1)} ${unit}`, label]}
              labelFormatter={() => ""}
              contentStyle={{
                fontSize: 11,
                padding: "2px 8px",
                background: "var(--viz-surface)",
                border: "1px solid var(--viz-grid)",
                borderRadius: 6,
                color: "var(--foreground)",
              }}
            />
            <Line
              type="monotone"
              dataKey={metric}
              stroke="var(--viz-series-1)"
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 3.5 }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
