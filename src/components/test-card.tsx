"use client";

import type { HydroTest } from "@/lib/types";

/** Compact result card — rendered in the dashboard and as generative UI in chat. */
export function TestCard({ test }: { test: HydroTest | undefined }) {
  if (!test) {
    return (
      <div className="rounded-lg border border-black/10 bg-[var(--viz-surface)] px-4 py-3 text-sm text-[var(--viz-muted)] dark:border-white/10">
        That test isn&apos;t in your history.
      </div>
    );
  }
  const rows: [string, string][] = [
    ["Body fat", `${test.body_fat_pct.toFixed(1)} %`],
    ["Lean mass", `${test.lean_mass_kg.toFixed(1)} kg`],
    ["Fat mass", `${test.fat_mass_kg.toFixed(1)} kg`],
    ["Body weight", `${test.body_weight_kg.toFixed(1)} kg`],
    ["Body density", `${test.body_density.toFixed(4)} g/mL`],
    ["Residual volume", `${test.residual_volume_l.toFixed(2)} L`],
  ];
  return (
    <div className="my-2 max-w-xs rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 shadow-sm dark:border-white/10">
      <div className="text-xs font-medium text-[var(--viz-muted)]">
        Hydrostatic test ·{" "}
        {new Date(test.test_date + "T00:00:00").toLocaleDateString(undefined, {
          dateStyle: "long",
        })}
      </div>
      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2">
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt className="text-[11px] text-[var(--viz-muted)]">{label}</dt>
            <dd className="text-sm font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      {test.notes && (
        <p className="mt-3 border-t border-black/5 pt-2 text-xs text-[var(--viz-text-secondary)] dark:border-white/5">
          {test.notes}
        </p>
      )}
    </div>
  );
}
