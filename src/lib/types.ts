export interface ClientSummary {
  id: number;
  first_name: string;
  last_name: string;
  sex: "M" | "F";
  birthdate: string;
  age: number;
}

export interface HydroTest {
  id: number;
  client_id: number;
  test_date: string;
  body_weight_kg: number;
  underwater_weight_kg: number;
  residual_volume_l: number;
  water_temp_c: number;
  water_density: number;
  body_density: number;
  body_fat_pct: number;
  fat_mass_kg: number;
  lean_mass_kg: number;
  notes: string | null;
}

// Type alias (not interface) so it satisfies JSON-serializable index
// signatures when passed to useAgentContext.
export type NormBand = {
  sex: "M" | "F";
  age_min: number;
  age_max: number;
  excellent_max: number;
  good_max: number;
  average_max: number;
  poor_max: number;
};

export const METRICS = {
  body_fat_pct: { label: "Body fat %", unit: "%" },
  lean_mass_kg: { label: "Lean mass", unit: "kg" },
  fat_mass_kg: { label: "Fat mass", unit: "kg" },
  body_weight_kg: { label: "Body weight", unit: "kg" },
} as const;

export type Metric = keyof typeof METRICS;

/** ISO dates; null = unbounded. Type alias for JSON-serializability (see NormBand). */
export type DateRange = {
  from: string | null;
  to: string | null;
};

export type ReportPhase =
  | "idle"
  | "fetching"
  | "computing"
  | "comparing"
  | "writing"
  | "done"
  | "error";

export interface ReportSection {
  title: string;
  content: string;
}

/** Shared state of the report_agent CoAgent (mirrors ReportState in Python). */
export interface ReportAgentState {
  client_id?: number | null;
  force?: boolean;
  phase?: ReportPhase;
  trends?: Record<string, unknown>;
  norms_comparison?: { category?: string };
  report?: { sections?: ReportSection[]; generated_on?: string };
}
