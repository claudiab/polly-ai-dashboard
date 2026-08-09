"use client";

import { createElement } from "react";
import {
  useAgentContext,
  useFrontendTool,
  useHumanInTheLoop,
  useRenderTool,
} from "@copilotkit/react-core/v2";
import { z } from "zod";
import { GoalConfirm, GoalPlanCard } from "@/components/goal-planner-ui";
import { MeasurementBreakdown } from "@/components/measurement-breakdown";
import { MiniTrendChart } from "@/components/mini-trend-chart";
import { RetestCard } from "@/components/retest-card";
import { TestCard } from "@/components/test-card";
import { METRICS, type ClientSummary, type DateRange, type HydroTest, type Metric, type NormBand } from "@/lib/types";

interface DashboardControls {
  client: ClientSummary | null;
  tests: HydroTest[];
  normBand: NormBand | null;
  metric: Metric;
  dateRange: DateRange;
  setMetric: (m: Metric) => void;
  setDateRange: (r: DateRange) => void;
  setHighlightTestId: (id: number | null) => void;
}

const metricSchema = z.enum(
  Object.keys(METRICS) as [Metric, ...Metric[]],
);

/** Registers the selected client's data as agent context, plus frontend
 *  tools that let the copilot drive the dashboard UI. */
export function useCopilotIntegration(controls: DashboardControls) {
  const { client, tests, normBand, metric, dateRange } = controls;

  // Condensed summary — this rides along on every chat request, so keep it
  // to the numbers the copilot actually needs (never raw DB dumps). Only the
  // latest tests carry full weighing detail; older ones keep just the fields
  // trend and highlight questions use (ids stay so tools can reference any test).
  const FULL_DETAIL_TESTS = 5;
  useAgentContext({
    description:
      "The signed-in client's profile, hydrostatic test history (oldest first; " +
      `only the latest ${FULL_DETAIL_TESTS} tests include full weighing detail), ` +
      "body-fat norm bands for their age/sex, and current dashboard view state.",
    value: client
      ? {
          profile: {
            client_id: client.id,
            name: `${client.first_name} ${client.last_name}`,
            sex: client.sex,
            age: client.age,
          },
          tests: [
            ...tests.slice(0, -FULL_DETAIL_TESTS).map((t) => ({
              id: t.id,
              date: t.test_date,
              body_fat_pct: t.body_fat_pct,
              lean_mass_kg: t.lean_mass_kg,
            })),
            ...tests.slice(-FULL_DETAIL_TESTS).map((t) => ({
              id: t.id,
              date: t.test_date,
              body_fat_pct: t.body_fat_pct,
              lean_mass_kg: t.lean_mass_kg,
              fat_mass_kg: t.fat_mass_kg,
              body_weight_kg: t.body_weight_kg,
              residual_volume_l: t.residual_volume_l,
              body_density: t.body_density,
              notes: t.notes,
            })),
          ],
          body_fat_norm_bands_pct: normBand,
          dashboard_view: { metric, dateRange },
        }
      : "No client selected yet — ask the user to pick one from the dropdown.",
  });

  useFrontendTool(
    {
      name: "set_chart_metric",
      description:
        "Switch which metric the dashboard chart displays (body fat %, lean mass, fat mass, or body weight).",
      parameters: z.object({ metric: metricSchema }),
      handler: async ({ metric: m }) => {
        controls.setMetric(m);
        return `Chart now shows ${METRICS[m].label}.`;
      },
    },
    [controls.setMetric],
  );

  useFrontendTool(
    {
      name: "set_date_range",
      description:
        "Filter the chart to a date range. Pass ISO dates (YYYY-MM-DD); omit a bound to leave it open. Omit both to show all tests.",
      parameters: z.object({
        from: z.string().optional().describe("Earliest test date to include, ISO format"),
        to: z.string().optional().describe("Latest test date to include, ISO format"),
      }),
      handler: async ({ from, to }) => {
        controls.setDateRange({ from: from ?? null, to: to ?? null });
        return `Chart filtered to ${from ?? "beginning"} – ${to ?? "now"}.`;
      },
    },
    [controls.setDateRange],
  );

  // Generative UI: these render components in the chat when the AGENT's
  // backend tools of the same name are called.
  useRenderTool(
    {
      name: "show_test_card",
      parameters: z.object({ test_id: z.number() }),
      render: ({ parameters }) =>
        createElement(TestCard, {
          test: tests.find((t) => t.id === parameters.test_id),
        }),
    },
    [tests],
  );

  useRenderTool(
    {
      name: "show_trend_mini_chart",
      parameters: z.object({ metric: metricSchema }),
      render: ({ parameters }) =>
        parameters.metric
          ? createElement(MiniTrendChart, { tests, metric: parameters.metric })
          : createElement("span", null),
    },
    [tests],
  );

  // Goal planner: human-in-the-loop confirmation gate. The agent proposes a
  // target; the run waits until the client answers via the rendered buttons.
  useHumanInTheLoop({
    name: "confirm_goal_target",
    description:
      "Ask the client to confirm a body-fat % goal before building a plan. Call this BEFORE create_goal_plan.",
    parameters: z.object({
      target_bf_pct: z.number().describe("proposed target body fat percentage"),
    }),
    render: GoalConfirm,
  });

  // Cards for the remaining backend workflow tools (rendered from tool RESULT).
  useRenderTool({
    name: "create_goal_plan",
    parameters: z.object({ client_id: z.number(), target_bf_pct: z.number() }),
    render: ({ status, result }) => createElement(GoalPlanCard, { status, result }),
  });

  useRenderTool({
    name: "recommend_retest",
    parameters: z.object({ client_id: z.number() }),
    render: ({ status, result }) => createElement(RetestCard, { status, result }),
  });

  useRenderTool({
    name: "show_measurement_breakdown",
    parameters: z.object({ test_id: z.number() }),
    render: ({ status, result }) => createElement(MeasurementBreakdown, { status, result }),
  });

  useFrontendTool(
    {
      name: "highlight_test",
      description:
        "Visually highlight one test on the chart and in the history table (e.g. the client's best test). Pass the test id from the context data, or null to clear.",
      parameters: z.object({
        test_id: z.number().nullable().describe("id of the test to highlight, or null to clear"),
      }),
      handler: async ({ test_id }) => {
        controls.setHighlightTestId(test_id);
        return test_id === null ? "Highlight cleared." : `Test ${test_id} highlighted.`;
      },
    },
    [controls.setHighlightTestId],
  );
}
