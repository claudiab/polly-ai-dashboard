"use client";

import { useState } from "react";

/* ---------- HITL confirm (useHumanInTheLoop render) ---------- */

interface ConfirmProps {
  args: Partial<{ target_bf_pct: number }>;
  status: string;
  respond?: (result: unknown) => Promise<void>;
}

/** Human-in-the-loop gate: the agent proposes a target and waits for the
 *  client's explicit confirmation before building the plan. */
export function GoalConfirm({ args, status, respond }: ConfirmProps) {
  const [answered, setAnswered] = useState<string | null>(null);
  const target = args.target_bf_pct;

  if (status === "complete" || answered) {
    return (
      <div className="my-2 rounded-lg border border-black/10 bg-[var(--viz-surface)] px-4 py-2.5 text-sm text-[var(--viz-text-secondary)] dark:border-white/10">
        Goal {answered === "cancelled" ? "cancelled" : `confirmed: ${target}% body fat`}
      </div>
    );
  }

  return (
    <div className="my-2 max-w-xs rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 shadow-sm dark:border-white/10">
      <p className="text-sm">
        Set a goal of <span className="font-semibold">{target}% body fat</span>?
      </p>
      <p className="mt-1 text-xs text-[var(--viz-muted)]">
        I&apos;ll build a milestone plan paced by your own progress rate.
      </p>
      <div className="mt-3 flex gap-2">
        <button
          className="rounded-md bg-foreground px-3 py-1.5 text-xs font-medium text-background transition-opacity hover:opacity-90 focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-40"
          disabled={!respond}
          onClick={() => {
            setAnswered("confirmed");
            void respond?.("confirmed");
          }}
        >
          Confirm goal
        </button>
        <button
          className="rounded-md border border-black/10 px-3 py-1.5 text-xs text-[var(--viz-text-secondary)] transition-colors hover:bg-black/5 focus-visible:outline-2 focus-visible:outline-offset-2 disabled:opacity-40 dark:border-white/10 dark:hover:bg-white/10"
          disabled={!respond}
          onClick={() => {
            setAnswered("cancelled");
            void respond?.("cancelled");
          }}
        >
          Not now
        </button>
      </div>
    </div>
  );
}

/* ---------- Plan card (useRenderTool for create_goal_plan) ---------- */

interface GoalPlan {
  current_bf_pct: number;
  target_bf_pct: number;
  already_achieved: boolean;
  monthly_rate_pct?: number;
  months?: number;
  feasible?: boolean;
  note: string;
  milestones: { date: string; target_bf_pct: number }[];
}

const fmtMonth = (iso: string) =>
  new Date(iso + "T00:00:00").toLocaleDateString(undefined, { month: "short", year: "numeric" });

export function GoalPlanCard({ status, result }: { status: string; result?: string }) {
  if (status !== "complete" || !result) {
    return (
      <div className="my-2 rounded-lg border border-black/10 bg-[var(--viz-surface)] px-4 py-2.5 text-sm text-[var(--viz-muted)] dark:border-white/10">
        Building your plan…
      </div>
    );
  }
  let plan: GoalPlan;
  try {
    plan = JSON.parse(result);
  } catch {
    return <div className="my-2 text-sm text-[var(--viz-muted)]">{result}</div>;
  }

  return (
    <div className="my-2 max-w-xs rounded-lg border border-black/10 bg-[var(--viz-surface)] p-4 shadow-sm dark:border-white/10">
      <div className="text-xs font-medium text-[var(--viz-muted)]">Goal plan</div>
      <div className="mt-1 text-sm font-semibold">
        {plan.current_bf_pct}% → {plan.target_bf_pct}% body fat
      </div>
      {plan.already_achieved ? (
        <p className="mt-2 text-xs text-[var(--viz-text-secondary)]">{plan.note}</p>
      ) : (
        <>
          <p className="mt-1 text-xs text-[var(--viz-text-secondary)]">
            ~{plan.monthly_rate_pct} pts/month · about {plan.months} month
            {plan.months === 1 ? "" : "s"}
            {plan.feasible === false ? " — consider an interim target" : ""}
          </p>
          <ol className="mt-3 space-y-1.5">
            {plan.milestones.slice(0, 6).map((m) => (
              <li key={m.date} className="flex justify-between text-xs tabular-nums">
                <span className="text-[var(--viz-muted)]">{fmtMonth(m.date)}</span>
                <span className="font-medium">{m.target_bf_pct}%</span>
              </li>
            ))}
            {plan.milestones.length > 6 && (
              <li className="text-xs text-[var(--viz-muted)]">
                …{plan.milestones.length - 6} more milestones
              </li>
            )}
          </ol>
          <p className="mt-3 border-t border-black/5 pt-2 text-[11px] text-[var(--viz-muted)] dark:border-white/5">
            {plan.note}
          </p>
        </>
      )}
    </div>
  );
}
