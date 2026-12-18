import type { Drilldown, Explanation, ScenarioList, Summary } from './types';

export const CLASS_ID = '4B';

const API_BASE: string = (import.meta.env.VITE_API_BASE ?? '').replace(/\/$/, '');

// Dev-only: VITE_USE_FIXTURES=true serves ./fixtures instead of calling the backend.
// Vite inlines this at build time, so the mock module is dropped from normal builds.
const USE_FIXTURES = import.meta.env.VITE_USE_FIXTURES === 'true';

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { Accept: 'application/json', ...(init?.headers ?? {}) },
  });
  if (!res.ok) {
    throw new ApiError(`Request to ${path} failed (${res.status})`, res.status);
  }
  return (await res.json()) as T;
}

/**
 * Builds a query string. `scenario` is passed on every GET once the Demo menu has
 * picked one, because serverless containers don't share the POST's in-memory state.
 */
function query(params: Record<string, string | null | undefined>): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v) q.set(k, v);
  }
  const s = q.toString();
  return s ? `?${s}` : '';
}

const classPath = (classId: string): string => `/api/classes/${encodeURIComponent(classId)}`;

export async function fetchSummary(scenario?: string | null, classId: string = CLASS_ID): Promise<Summary> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockSummary(scenario);
  return request<Summary>(`${classPath(classId)}/summary${query({ scenario })}`);
}

export async function fetchExplanation(
  scenario?: string | null,
  classId: string = CLASS_ID,
): Promise<Explanation> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockExplanation(scenario);
  return request<Explanation>(`${classPath(classId)}/explanation${query({ scenario })}`);
}

export async function fetchDrilldown(
  factId: string,
  scenario?: string | null,
  classId: string = CLASS_ID,
): Promise<Drilldown> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockDrilldown(factId, scenario);
  return request<Drilldown>(`${classPath(classId)}/drilldown${query({ fact_id: factId, scenario })}`);
}

export async function fetchScenarios(): Promise<ScenarioList> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockScenarios();
  return request<ScenarioList>('/api/scenarios');
}

export async function selectScenario(name: string): Promise<{ current: string }> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockSelectScenario(name);
  return request<{ current: string }>(`/api/scenarios/${encodeURIComponent(name)}`, { method: 'POST' });
}
