import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import { drilldownFor, explanationFor, fixtureSummaries } from './mockApi';
import type { Summary } from './types';

// Every frontend/fixtures/summary_*.json, loaded via import.meta.glob in mockApi.
const scenarios = [...fixtureSummaries.entries()];

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
}

/** Routes the app's API calls to the fixtures for one scenario. */
function mockFetch(summary: Summary) {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = new URL(String(input), 'http://localhost');
    const path = url.pathname;
    if (path === '/api/classes/4B/summary') return json(summary);
    if (path === '/api/classes/4B/explanation') return json(explanationFor(summary));
    if (path === '/api/classes/4B/drilldown') {
      return json(drilldownFor(summary, url.searchParams.get('fact_id') ?? ''));
    }
    if (path === '/api/scenarios') {
      return json({ current: summary.scenario, scenarios: [{ name: summary.scenario, description: '' }] });
    }
    return json({ detail: 'not found' }, 404);
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('Class Pulse screen', () => {
  it('has summary fixtures to test', () => {
    expect(scenarios.length).toBeGreaterThan(0);
  });

  it.each(scenarios)('renders all five sections for "%s"', async (_name, summary) => {
    const fetchMock = mockFetch(summary);
    vi.stubGlobal('fetch', fetchMock);
    const user = userEvent.setup();
    render(<App />);

    // 1. Verdict banner: status word and line.
    const verdict = await screen.findByTestId('verdict');
    expect(within(verdict).getByRole('heading', { level: 1 })).toHaveTextContent(summary.verdict.word);
    expect(verdict).toHaveTextContent(summary.verdict.line);

    // 2. Three tiles, each number with its target.
    const tiles = screen.getByTestId('tiles');
    expect(within(tiles).getAllByRole('button')).toHaveLength(summary.tiles.length);
    for (const tile of summary.tiles) {
      for (const m of tile.metrics) {
        expect(tiles).toHaveTextContent(`${m.value}% (target ${m.target}%)`);
      }
    }

    // 3. Heatmap: one row per standard.
    const heatmap = screen.getByTestId('heatmap');
    for (const row of summary.heatmap.rows) {
      expect(heatmap).toHaveTextContent(row.label);
    }

    // 4. Explanation panel: renders, then fills in.
    const explain = screen.getByTestId('explain');
    await waitFor(() => expect(within(explain).getByTestId('explain-next')).toBeInTheDocument());
    if (summary.top_issue == null) {
      expect(within(explain).getByTestId('all-clear')).toHaveTextContent(/nothing needs fixing/i);
    }

    // 5. Drill-down opens from a clickable heatmap cell (or a tile), and Escape closes it.
    const cellButtons = within(heatmap).queryAllByTestId('heatmap-cell-button');
    const opener = cellButtons[0] ?? within(tiles).getAllByRole('button')[0]!;
    await user.click(opener);
    const panel = await screen.findByRole('dialog');
    expect(panel).toHaveAttribute('data-testid', 'drilldown');
    await waitFor(() => expect(within(panel).queryByText('Loading…')).not.toBeInTheDocument());
    expect(panel).toHaveFocus();
    await user.keyboard('{Escape}');
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(opener).toHaveFocus();

    // Tiles open the drill-down for their own fact.
    const lastTile = within(tiles).getAllByRole('button').at(-1)!;
    await user.click(lastTile);
    await screen.findByRole('dialog');
    const drillCalls = fetchMock.mock.calls.map(([u]) => String(u)).filter((u) => u.includes('/drilldown'));
    expect(drillCalls.at(-1)).toContain(`fact_id=${summary.tiles.at(-1)!.drill_fact_id}`);
    await user.click(screen.getByRole('button', { name: /close scholar list/i }));
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });

  it('never says "students"', async () => {
    for (const [, summary] of scenarios) {
      vi.stubGlobal('fetch', mockFetch(summary));
      const { unmount } = render(<App />);
      await screen.findByTestId('verdict');
      await waitFor(() => expect(screen.getByTestId('explain-next')).toBeInTheDocument());
      expect(document.body.textContent ?? '').not.toMatch(/students?/i);
      unmount();
    }
  });

  it('shows a retry when the summary fails to load', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => json({ detail: 'down' }, 500)),
    );
    render(<App />);
    expect(await screen.findByRole('alert')).toHaveTextContent(/could not load/i);
  });

  it('uses summary.explanation without calling /explanation when present', async () => {
    const [, base] = scenarios[0]!;
    const summary: Summary = { ...base, explanation: explanationFor(base) };
    const fetchMock = mockFetch(summary);
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    await screen.findByTestId('explain-next');
    expect(fetchMock.mock.calls.some(([u]) => String(u).includes('/explanation'))).toBe(false);
  });
});
