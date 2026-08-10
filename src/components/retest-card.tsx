"use client";

interface Recommendation {
  last_test_date: string;
  median_cadence_days: number | null;
  progress_rate_pct_per_month: number;
  recommended_interval_weeks: number;
  recommended_date: string;
  rationale: string;
}

const fmtDate = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString(undefined, { dateStyle: "medium" });

/** In-chat card for the recommend_retest tool result. */
export function RetestCard({ status, result }: { status: string; result?: string }) {
  if (status !== "complete" || !result) {
    return (
      <div className="my-2 rounded-lg border border-black/10 bg-[var(--viz-surface)] px-4 py-2.5 text-sm text-[var(--viz-muted)] dark:border-white/10">
        Checking your testing cadence…
      </div>
    );
  }
  let rec: Recommendation;
  try {
    rec = JSON.parse(result);
  } catch {
    return <div className="my-2 text-sm text-[var(--viz-muted)]">{result}</div>;
  }

  return (
    <div className="my-2 max-w-xs rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 shadow-sm dark:border-white/10">
      <div className="text-xs font-medium text-[var(--viz-muted)]">Next test recommendation</div>
      <div className="mt-1 text-sm font-semibold">
        {fmtDate(rec.recommended_date)}
        <span className="ml-1.5 text-xs font-normal text-[var(--viz-text-secondary)]">
          (~{rec.recommended_interval_weeks} weeks after your last test)
        </span>
      </div>
      <p className="mt-2 text-xs text-[var(--viz-text-secondary)]">
        Recommended because {rec.rationale}.
      </p>
      <dl className="mt-3 grid grid-cols-2 gap-x-4 gap-y-2 border-t border-black/5 pt-2 dark:border-white/5">
        <div>
          <dt className="text-[11px] text-[var(--viz-muted)]">Last test</dt>
          <dd className="text-xs font-medium">{fmtDate(rec.last_test_date)}</dd>
        </div>
        <div>
          <dt className="text-[11px] text-[var(--viz-muted)]">Current rate</dt>
          <dd className="text-xs font-medium tabular-nums">
            {rec.progress_rate_pct_per_month} pts/mo
          </dd>
        </div>
      </dl>
    </div>
  );
}
