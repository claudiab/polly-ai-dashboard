"use client";

interface Breakdown {
  test_date: string;
  dry_weight_kg: number;
  underwater_weight_kg: number;
  water_temp_c: number;
  water_density: number;
  residual_volume_l: number;
  body_volume_l: number;
  body_density: number;
  body_fat_pct: number;
}

/** Results-explainer card: the equation chain from raw weighing numbers to
 *  body fat %, using the client's actual test values. */
export function MeasurementBreakdown({ status, result }: { status: string; result?: string }) {
  if (status !== "complete" || !result) {
    return (
      <div className="my-2 rounded-lg border border-black/10 bg-[var(--viz-surface)] px-4 py-2.5 text-sm text-[var(--viz-muted)] dark:border-white/10">
        Working through the physics…
      </div>
    );
  }
  let b: Breakdown;
  try {
    b = JSON.parse(result);
  } catch {
    return <div className="my-2 text-sm text-[var(--viz-muted)]">{result}</div>;
  }

  const steps: { label: string; detail: string; value: string }[] = [
    {
      label: "1 · Weigh dry, then underwater",
      detail: "The difference is the water you displace (Archimedes).",
      value: `${b.dry_weight_kg} kg → ${b.underwater_weight_kg} kg`,
    },
    {
      label: "2 · Body volume",
      detail: `(dry − underwater) ÷ water density (${b.water_density} at ${b.water_temp_c}°C), minus ${b.residual_volume_l} L residual lung air`,
      value: `${b.body_volume_l} L`,
    },
    {
      label: "3 · Body density",
      detail: "dry weight ÷ body volume",
      value: `${b.body_density} g/mL`,
    },
    {
      label: "4 · Siri equation",
      detail: "BF% = 495 ÷ density − 450",
      value: `${b.body_fat_pct}% body fat`,
    },
  ];

  return (
    <div className="my-2 max-w-xs rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 shadow-sm dark:border-white/10">
      <div className="text-xs font-medium text-[var(--viz-muted)]">
        How your{" "}
        {new Date(b.test_date + "T00:00:00").toLocaleDateString(undefined, { dateStyle: "medium" })}{" "}
        result was measured
      </div>
      <ol className="mt-3 space-y-3">
        {steps.map((s) => (
          <li key={s.label}>
            <div className="flex items-baseline justify-between gap-2">
              <span className="text-xs font-medium">{s.label}</span>
              <span className="text-xs font-semibold tabular-nums">{s.value}</span>
            </div>
            <p className="mt-0.5 text-[11px] leading-snug text-[var(--viz-muted)]">{s.detail}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
