// Shapes returned by the Class Pulse API (see docs/PRD.md section 9.1 and frontend/fixtures).

export type Status = 'green' | 'yellow' | 'red';
export type ClassStatus = 'winning' | 'watch' | 'losing';

export interface Fact {
  id: string;
  key: string;
  type: string;
  label: string;
  subject?: string;
  standard?: string;
  description?: string;
  value: number;
  target: number;
  value_2wk_ago?: number | null;
  change_2wk?: number | null;
  scholars_below?: number | null;
  status: Status;
  min_absences?: number;
  weekday?: string;
  other_days_value?: number;
}

export interface Context {
  class_name: string;
  as_of: string;
  class_size: number;
  window_weeks: number;
  window_days: number;
}

export interface ClassInfo {
  name: string;
  teacher_name: string;
  grade: number;
}

export interface Verdict {
  status: ClassStatus;
  word: string;
  area: string | null;
  fact_id: string | null;
  line: string;
}

export interface TileMetric {
  label: string;
  fact_id: string;
  status: Status;
  value: number;
  target: number;
  change_2wk?: number | null;
}

export interface SparkPoint {
  week: string;
  value: number | null;
}

export interface TileFlag {
  fact_id: string;
  status: Status;
  text: string;
}

export interface Tile {
  key: string;
  title: string;
  status: Status;
  metrics: TileMetric[];
  sparkline: SparkPoint[];
  sparkline_secondary?: SparkPoint[];
  flags: TileFlag[];
  drill_fact_id: string;
}

export interface HeatCell {
  week: string;
  value: number | null;
  status: Status | null;
}

export interface HeatRow {
  standard: string;
  label: string;
  subject: string;
  fact_id: string;
  status: Status;
  cells: HeatCell[];
}

export interface Heatmap {
  weeks: string[];
  target: number;
  rows: HeatRow[];
}

export interface Segment {
  text: string;
  fact_id?: string | null;
  field?: string | null;
}

export interface ExplanationMeta {
  cached?: boolean;
  latency_ms?: number;
  fallback_reason?: string | null;
  model?: string | null;
}

export interface Explanation {
  why: string;
  next_step: string;
  cited_facts: string[];
  top_issue: string | null;
  source: 'ai' | 'template';
  why_segments?: Segment[];
  next_step_segments?: Segment[];
  meta?: ExplanationMeta;
}

export interface Summary {
  class_status: ClassStatus;
  context: Context;
  facts: Fact[];
  top_issue: string | null;
  scenario: string;
  class: ClassInfo;
  verdict: Verdict;
  tiles: Tile[];
  heatmap: Heatmap;
  explanation: Explanation | null;
}

export interface DrillScholar {
  id: string;
  name: string;
  current: number;
  trend: number[];
  target: number;
  status: Status;
  note?: string | null;
}

export interface Drilldown {
  fact_id: string;
  title: string;
  metric: string;
  target: number;
  status: Status;
  below_target: number;
  scholars: DrillScholar[];
}

export interface ScenarioInfo {
  name: string;
  description: string;
}

export interface ScenarioList {
  current: string;
  scenarios: ScenarioInfo[];
}
