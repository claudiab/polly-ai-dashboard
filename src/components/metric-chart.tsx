"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceDot,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { METRICS, type DateRange, type HydroTest, type Metric, type NormBand } from "@/lib/types";

interface Props {
  tests: HydroTest[];
  metric: Metric;
  dateRange: DateRange;
  highlightTestId: number | null;
  normBand: NormBand | null;
}

const fmtDate = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString(undefined, { month: "short", year: "2-digit" });

function TooltipContent({
  active,
  payload,
  metric,
}: {
  active?: boolean;
  payload?: Array<{ payload: HydroTest }>;
  metric: Metric;
}) {
  if (!active || !payload?.length) return null;
  const t = payload[0].payload;
  return (
    <div className="rounded-md border border-black/10 bg-[var(--viz-surface)] px-3 py-2 text-xs shadow-md dark:border-white/10">
      <div className="font-medium">
        {new Date(t.test_date + "T00:00:00").toLocaleDateString(undefined, {
          dateStyle: "medium",
        })}
      </div>
      <div className="mt-1 text-[var(--viz-text-secondary)]">
        {METRICS[metric].label}:{" "}
        <span className="font-semibold text-[var(--foreground)]">
          {t[metric]} {METRICS[metric].unit}
        </span>
      </div>
      {t.notes && <div className="mt-1 max-w-52 text-[var(--viz-muted)]">{t.notes}</div>}
    </div>
  );
}

export function MetricChart({ tests, metric, dateRange, highlightTestId, normBand }: Props) {
  const data = tests.filter(
    (t) =>
      (!dateRange.from || t.test_date >= dateRange.from) &&
      (!dateRange.to || t.test_date <= dateRange.to),
  );
  const highlighted = data.find((t) => t.id === highlightTestId);

  // Norm bands only make sense on the body-fat axis.
  const bands =
    metric === "body_fat_pct" && normBand
      ? [
          { y1: 0, y2: normBand.excellent_max, label: "excellent" },
          { y1: normBand.excellent_max, y2: normBand.good_max, label: "good" },
          { y1: normBand.good_max, y2: normBand.average_max, label: "average" },
          { y1: normBand.average_max, y2: normBand.poor_max, label: "below avg" },
        ]
      : [];

  if (data.length === 0) {
    return (
      <div className="flex h-72 items-center justify-center rounded-lg border border-black/10 bg-[var(--viz-surface)] text-sm text-[var(--viz-muted)] dark:border-white/10">
        No tests in the selected range.
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 dark:border-white/10">
      <ResponsiveContainer width="100%" height={290}>
        <LineChart data={data} margin={{ top: 8, right: 64, bottom: 4, left: 0 }}>
          <CartesianGrid stroke="var(--viz-grid)" strokeWidth={1} vertical={false} />
          <XAxis
            dataKey="test_date"
            tickFormatter={fmtDate}
            tick={{ fill: "var(--viz-muted)", fontSize: 11 }}
            stroke="var(--viz-axis)"
            tickLine={false}
          />
          <YAxis
            domain={["auto", "auto"]}
            tick={{ fill: "var(--viz-muted)", fontSize: 11 }}
            stroke="var(--viz-axis)"
            tickLine={false}
            width={40}
            unit={metric === "body_fat_pct" ? "%" : ""}
          />
          {/* Alternate recessive washes per band; identity carried by the edge labels. */}
          {bands.map((b, i) => (
            <ReferenceArea
              key={b.label}
              y1={b.y1}
              y2={b.y2}
              fill={i % 2 === 0 ? "var(--viz-band)" : "transparent"}
              stroke="none"
              ifOverflow="hidden"
              label={{
                value: b.label,
                position: "insideRight",
                fill: "var(--viz-muted)",
                fontSize: 10,
              }}
            />
          ))}
          <Tooltip
            content={<TooltipContent metric={metric} />}
            cursor={{ stroke: "var(--viz-axis)", strokeDasharray: "3 3" }}
          />
          <Line
            type="monotone"
            dataKey={metric}
            stroke="var(--viz-series-1)"
            strokeWidth={2}
            dot={{ r: 3.5, fill: "var(--viz-series-1)", strokeWidth: 0 }}
            activeDot={{ r: 5 }}
            isAnimationActive={false}
          />
          {highlighted && (
            <ReferenceDot
              x={highlighted.test_date}
              y={highlighted[metric]}
              r={8}
              fill="var(--viz-series-1)"
              stroke="var(--viz-surface)"
              strokeWidth={2}
              ifOverflow="hidden"
            />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
