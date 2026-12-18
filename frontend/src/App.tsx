import { useCallback, useEffect, useState } from 'react';
import { fetchExplanation, fetchSummary, selectScenario } from './api';
import { DemoMenu } from './components/DemoMenu';
import { DrilldownPanel } from './components/DrilldownPanel';
import { ExplainPanel, type ExplainState } from './components/ExplainPanel';
import { Heatmap } from './components/Heatmap';
import { Tile } from './components/Tile';
import { VerdictBanner } from './components/VerdictBanner';
import type { Explanation, Summary } from './types';

export default function App() {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loadError, setLoadError] = useState(false);
  const [switching, setSwitching] = useState(false);
  // Scenario picked in the Demo menu; sent on every GET (serverless containers don't share state).
  const [scenario, setScenario] = useState<string | null>(null);

  const [explanation, setExplanation] = useState<Explanation | null>(null);
  const [explainState, setExplainState] = useState<ExplainState>('loading');
  const [explainAttempt, setExplainAttempt] = useState(0);

  const [drillFactId, setDrillFactId] = useState<string | null>(null);

  const loadSummary = useCallback(async (name: string | null) => {
    try {
      const data = await fetchSummary(name);
      setSummary(data);
      setLoadError(false);
    } catch {
      setLoadError(true);
    }
  }, []);

  useEffect(() => {
    void loadSummary(null);
  }, [loadSummary]);

  // Render the screen right away; fetch the explanation separately if the summary lacks one.
  useEffect(() => {
    if (!summary) return;
    if (summary.explanation) {
      setExplanation(summary.explanation);
      setExplainState('ready');
      return;
    }
    let cancelled = false;
    setExplanation(null);
    setExplainState('loading');
    fetchExplanation(summary.scenario)
      .then((e) => {
        if (cancelled) return;
        setExplanation(e);
        setExplainState('ready');
      })
      .catch(() => {
        if (!cancelled) setExplainState('error');
      });
    return () => {
      cancelled = true;
    };
  }, [summary, explainAttempt]);

  const switchScenario = useCallback(
    async (name: string) => {
      setSwitching(true);
      setDrillFactId(null);
      try {
        await selectScenario(name);
      } catch {
        // The POST is a convenience; the ?scenario= param below is what counts.
      }
      setScenario(name);
      await loadSummary(name);
      setSwitching(false);
    },
    [loadSummary],
  );

  const openDrill = useCallback((factId: string) => setDrillFactId(factId), []);
  const closeDrill = useCallback(() => setDrillFactId(null), []);

  if (!summary) {
    return (
      <main className="flex h-full items-center justify-center p-6">
        {loadError ? (
          <div role="alert" className="max-w-md rounded-xl border border-gray-200 bg-white p-6 text-center shadow-sm">
            <p className="text-lg font-semibold">Class data could not load.</p>
            <p className="mt-1 text-sm text-gray-600">Check your connection, then try again.</p>
            <button
              type="button"
              onClick={() => void loadSummary(scenario)}
              className="mt-4 rounded-md bg-gray-900 px-4 py-2 text-sm font-semibold text-white hover:bg-gray-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gray-900"
            >
              Try again
            </button>
          </div>
        ) : (
          <p role="status" className="text-gray-500">
            Loading your class…
          </p>
        )}
      </main>
    );
  }

  const currentScenario = scenario ?? summary.scenario;

  return (
    <>
      <main
        className="mx-auto flex h-full max-w-[1600px] flex-col gap-3 overflow-hidden p-4"
        aria-hidden={drillFactId ? true : undefined}
      >
        <VerdictBanner
          verdict={summary.verdict}
          classInfo={summary.class}
          context={summary.context}
          corner={<DemoMenu current={currentScenario} onSelect={switchScenario} busy={switching} />}
        />

        <section aria-label="Math, reading, attendance and homework" data-testid="tiles" className="grid h-[178px] shrink-0 grid-cols-3 gap-3">
          {summary.tiles.map((tile) => (
            <Tile key={tile.key} tile={tile} facts={summary.facts} onOpen={openDrill} />
          ))}
        </section>

        <div className="grid min-h-0 flex-1 grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)] gap-3">
          <Heatmap heatmap={summary.heatmap} onOpen={openDrill} />
          <ExplainPanel
            explanation={explanation}
            state={explainState}
            facts={summary.facts}
            topIssue={summary.top_issue}
            onRetry={() => setExplainAttempt((n) => n + 1)}
          />
        </div>
      </main>

      {drillFactId && <DrilldownPanel factId={drillFactId} scenario={currentScenario} onClose={closeDrill} />}
    </>
  );
}
