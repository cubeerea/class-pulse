// Dev/test-only fixture server. Loaded by api.ts only when VITE_USE_FIXTURES=true,
// and imported directly by the smoke test. Never part of a normal production bundle.
import type { Drilldown, Explanation, Fact, ScenarioList, Segment, Summary } from './types';

const summaryFiles = import.meta.glob<Summary>('../fixtures/summary_*.json', {
  eager: true,
  import: 'default',
});
const explanationFiles = import.meta.glob<Explanation>('../fixtures/explanation_*.json', {
  eager: true,
  import: 'default',
});
const drilldownFiles = import.meta.glob<Drilldown>('../fixtures/drilldown_*.json', {
  eager: true,
  import: 'default',
});

function byScenario<T>(files: Record<string, T>, prefix: string): Map<string, T> {
  const out = new Map<string, T>();
  for (const [path, data] of Object.entries(files)) {
    const match = new RegExp(`${prefix}_(.+)\\.json$`).exec(path);
    if (match?.[1]) out.set(match[1], data);
  }
  return out;
}

export const fixtureSummaries: Map<string, Summary> = byScenario(summaryFiles, 'summary');
const fixtureExplanations = byScenario(explanationFiles, 'explanation');
const fixtureDrilldowns = byScenario(drilldownFiles, 'drilldown');

const pct = (n: number): string => `${n}%`;

/** A template-style explanation built from the top fact, for fixtures without one. */
export function explanationFor(summary: Summary): Explanation {
  const fromFile = fixtureExplanations.get(summary.scenario);
  if (fromFile) return fromFile;

  const top: Fact | undefined = summary.facts.find((f) => f.id === summary.top_issue);
  if (!top) {
    const why = summary.verdict.line;
    const next = 'No fix needed. Keep today’s plan.';
    return {
      why,
      next_step: next,
      cited_facts: [],
      top_issue: null,
      source: 'template',
      why_segments: [{ text: why }],
      next_step_segments: [{ text: next }],
    };
  }
  const why: Segment[] = [
    { text: `${top.label}${top.standard ? ` (${top.standard})` : ''} is at ` },
    { text: pct(top.value), fact_id: top.id, field: 'value' },
    { text: ' against a ' },
    { text: pct(top.target), fact_id: top.id, field: 'target' },
    { text: ' target' },
  ];
  if (top.value_2wk_ago != null) {
    why.push({ text: ', down from ' });
    why.push({ text: pct(top.value_2wk_ago), fact_id: top.id, field: 'value_2wk_ago' });
    why.push({ text: ' in ' });
    why.push({ text: String(summary.context.window_weeks), fact_id: null, field: 'window_weeks' });
    why.push({ text: ' weeks' });
  }
  why.push({ text: '.' });
  const next: Segment[] = [{ text: 'Meet with the ' }];
  if (top.scholars_below != null) {
    next.push({ text: String(top.scholars_below), fact_id: top.id, field: 'scholars_below' });
    next.push({ text: ' scholars' });
  } else {
    next.push({ text: 'scholars' });
  }
  next.push({ text: ` below target on ${top.label.toLowerCase()} in a small group tomorrow.` });
  return {
    why: why.map((s) => s.text).join(''),
    next_step: next.map((s) => s.text).join(''),
    cited_facts: [top.id],
    top_issue: top.id,
    source: 'template',
    why_segments: why,
    next_step_segments: next,
  };
}

/** The scenario's drill-down fixture when it matches, else an empty list for that fact. */
export function drilldownFor(summary: Summary, factId: string): Drilldown {
  const fromFile = fixtureDrilldowns.get(summary.scenario);
  if (fromFile && fromFile.fact_id === factId) return fromFile;
  const fact = summary.facts.find((f) => f.id === factId);
  return {
    fact_id: factId,
    title: fact ? `${fact.label}${fact.standard ? ` (${fact.standard})` : ''}` : factId,
    metric: fact?.type === 'attendance' ? 'Attendance' : 'Score',
    target: fact?.target ?? 0,
    status: fact?.status ?? 'green',
    below_target: fact?.scholars_below ?? 0,
    scholars: [],
  };
}

// ---- Mock "server" state for VITE_USE_FIXTURES=true -------------------------

let current: string = fixtureSummaries.has('fractions_slide')
  ? 'fractions_slide'
  : (fixtureSummaries.keys().next().value ?? '');

const wait = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms));

function summaryFor(scenario?: string | null): Summary {
  const name = scenario || current;
  const s = fixtureSummaries.get(name);
  if (!s) throw new Error(`No fixture for scenario "${name}"`);
  return s;
}

export async function mockSummary(scenario?: string | null): Promise<Summary> {
  await wait(150);
  return summaryFor(scenario);
}

export async function mockExplanation(scenario?: string | null): Promise<Explanation> {
  await wait(700);
  return explanationFor(summaryFor(scenario));
}

export async function mockDrilldown(factId: string, scenario?: string | null): Promise<Drilldown> {
  await wait(150);
  return drilldownFor(summaryFor(scenario), factId);
}

export async function mockScenarios(): Promise<ScenarioList> {
  await wait(50);
  return {
    current,
    scenarios: [...fixtureSummaries.values()].map((s) => ({
      name: s.scenario,
      description: s.verdict.line,
    })),
  };
}

export async function mockSelectScenario(name: string): Promise<{ current: string }> {
  await wait(50);
  if (!fixtureSummaries.has(name)) throw new Error(`Unknown scenario "${name}"`);
  current = name;
  return { current };
}
