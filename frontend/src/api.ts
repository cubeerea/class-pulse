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

export async function fetchSummary(classId: string = CLASS_ID): Promise<Summary> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockSummary();
  return request<Summary>(`/api/classes/${encodeURIComponent(classId)}/summary`);
}

export async function fetchExplanation(classId: string = CLASS_ID): Promise<Explanation> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockExplanation();
  return request<Explanation>(`/api/classes/${encodeURIComponent(classId)}/explanation`);
}

export async function fetchDrilldown(factId: string, classId: string = CLASS_ID): Promise<Drilldown> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockDrilldown(factId);
  const q = new URLSearchParams({ fact_id: factId });
  return request<Drilldown>(`/api/classes/${encodeURIComponent(classId)}/drilldown?${q.toString()}`);
}

export async function fetchScenarios(): Promise<ScenarioList> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockScenarios();
  return request<ScenarioList>('/api/scenarios');
}

export async function selectScenario(name: string): Promise<{ current: string }> {
  if (USE_FIXTURES) return (await import('./mockApi')).mockSelectScenario(name);
  return request<{ current: string }>(`/api/scenarios/${encodeURIComponent(name)}`, { method: 'POST' });
}
