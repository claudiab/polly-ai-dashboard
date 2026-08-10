"use client";

import type { HydroTest } from "@/lib/types";

interface Props {
  tests: HydroTest[];
  highlightTestId: number | null;
}

export function TestHistoryTable({ tests, highlightTestId }: Props) {
  if (tests.length === 0) return null;
  return (
    <div className="overflow-x-auto rounded-lg border border-black/10 bg-[var(--viz-surface)] dark:border-white/10">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-black/10 text-left text-xs text-[var(--viz-muted)] dark:border-white/10">
            <th className="px-4 py-2.5 font-medium">Date</th>
            <th className="px-4 py-2.5 text-right font-medium">Weight (kg)</th>
            <th className="px-4 py-2.5 text-right font-medium">Body fat %</th>
            <th className="px-4 py-2.5 text-right font-medium">Fat mass (kg)</th>
            <th className="px-4 py-2.5 text-right font-medium">Lean mass (kg)</th>
            <th className="px-4 py-2.5 font-medium">Notes</th>
          </tr>
        </thead>
        <tbody className="tabular-nums">
          {[...tests].reverse().map((t) => (
            <tr
              key={t.id}
              className={`border-b border-black/5 last:border-0 dark:border-white/5 ${
                t.id === highlightTestId ? "bg-[var(--viz-band)]" : ""
              }`}
            >
              <td className="px-4 py-2">
                {new Date(t.test_date + "T00:00:00").toLocaleDateString(undefined, {
                  dateStyle: "medium",
                })}
              </td>
              <td className="px-4 py-2 text-right">{t.body_weight_kg.toFixed(1)}</td>
              <td className="px-4 py-2 text-right font-medium">{t.body_fat_pct.toFixed(1)}</td>
              <td className="px-4 py-2 text-right">{t.fat_mass_kg.toFixed(1)}</td>
              <td className="px-4 py-2 text-right">{t.lean_mass_kg.toFixed(1)}</td>
              <td className="max-w-64 truncate px-4 py-2 text-xs text-[var(--viz-text-secondary)]">
                {t.notes ?? "—"}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
