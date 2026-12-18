import { useEffect, useRef, useState } from 'react';
import { fetchDrilldown } from '../api';
import type { Drilldown } from '../types';
import { Sparkline } from './Sparkline';
import { StatusChip, StatusIcon, pct } from './status';

interface Props {
  factId: string;
  scenario: string | null;
  onClose: () => void;
}

type LoadState = { kind: 'loading' } | { kind: 'error' } | { kind: 'ready'; data: Drilldown };

const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';

/** Side panel with the scholars behind a fact. Same screen; Escape or Close returns focus. */
export function DrilldownPanel({ factId, scenario, onClose }: Props) {
  const [state, setState] = useState<LoadState>({ kind: 'loading' });
  const [attempt, setAttempt] = useState(0);
  const panelRef = useRef<HTMLElement>(null);

  // Focus the panel on open; give focus back to whatever opened it on close.
  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    panelRef.current?.focus();
    return () => {
      opener?.focus();
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    setState({ kind: 'loading' });
    fetchDrilldown(factId, scenario)
      .then((data) => {
        if (!cancelled) setState({ kind: 'ready', data });
      })
      .catch(() => {
        if (!cancelled) setState({ kind: 'error' });
      });
    return () => {
      cancelled = true;
    };
  }, [factId, scenario, attempt]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault();
        onClose();
        return;
      }
      if (e.key !== 'Tab' || !panelRef.current) return;
      // Keep keyboard focus inside the panel while it is open.
      const items = [...panelRef.current.querySelectorAll<HTMLElement>(FOCUSABLE)];
      const first = items[0];
      const last = items[items.length - 1];
      if (!first || !last) return;
      const active = document.activeElement;
      if (e.shiftKey && (active === first || active === panelRef.current)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && active === last) {
        e.preventDefault();
        first.focus();
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  const data = state.kind === 'ready' ? state.data : null;

  return (
    <div className="fixed inset-0 z-40">
      <div className="animate-fade-in absolute inset-0 bg-gray-900/30" aria-hidden="true" onClick={onClose} />
      <aside
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="drill-title"
        tabIndex={-1}
        data-testid="drilldown"
        className="animate-slide-in absolute top-0 right-0 flex h-full w-[440px] max-w-full flex-col bg-white shadow-2xl focus:outline-none"
      >
        <header className="flex items-start justify-between gap-3 border-b border-gray-200 px-5 pt-4 pb-3">
          <div className="min-w-0">
            <p className="text-xs font-bold tracking-wider text-gray-500 uppercase">Scholars behind this</p>
            <h2 id="drill-title" className="mt-0.5 text-xl font-bold text-gray-900">
              {data ? data.title : 'Loading…'}
            </h2>
            {data && (
              <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-gray-700">
                <StatusChip status={data.status} />
                <span>
                  {data.below_target} of {data.scholars.length || '–'} scholars below target ({pct(data.target)})
                </span>
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close scholar list"
            className="-mr-1 shrink-0 rounded-md p-1.5 text-gray-600 hover:bg-gray-100 hover:text-gray-900 focus-visible:outline-2 focus-visible:outline-gray-900"
          >
            <svg viewBox="0 0 20 20" className="h-5 w-5" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth={2.2}>
              <path d="M5 5l10 10M15 5L5 15" strokeLinecap="round" />
            </svg>
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-5 py-3">
          {state.kind === 'loading' && (
            <ul className="flex flex-col gap-2" aria-hidden="true">
              {Array.from({ length: 6 }, (_, i) => (
                <li key={i} className="h-12 animate-pulse rounded-lg bg-gray-100" />
              ))}
            </ul>
          )}
          {state.kind === 'error' && (
            <div className="text-sm text-gray-700">
              <p>The scholar list could not load.</p>
              <button
                type="button"
                onClick={() => setAttempt((a) => a + 1)}
                className="mt-2 rounded-md border border-gray-300 px-3 py-1 font-medium hover:bg-gray-50 focus-visible:outline-2 focus-visible:outline-gray-900"
              >
                Try again
              </button>
            </div>
          )}
          {data && data.scholars.length === 0 && (
            <p className="text-sm text-gray-600">No scholar detail for this yet.</p>
          )}
          {data && data.scholars.length > 0 && (
            <>
              <p className="mb-2 text-xs text-gray-500">
                {data.metric} · most need first · line shows the last {data.scholars[0]?.trend.length ?? 0} weeks
              </p>
              <ol className="flex flex-col divide-y divide-gray-100" aria-label={`Scholars, most need first`}>
                {data.scholars.map((s) => (
                  <li key={s.id} className="flex items-center gap-3 py-2" data-testid="drill-scholar">
                    <StatusIcon status={s.status} className="h-5 w-5" title={s.status === 'green' ? 'On track' : s.status === 'yellow' ? 'Watch' : 'Off track'} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-semibold text-gray-900">{s.name}</p>
                      {s.note && <p className="truncate text-xs text-gray-600">{s.note}</p>}
                    </div>
                    {s.trend.length > 1 && (
                      <Sparkline
                        data={s.trend.map((v, i) => ({ label: `Week ${i + 1}`, value: v }))}
                        target={s.target}
                        status={s.status}
                        width={84}
                        height={28}
                        name={`${s.name}'s ${data.metric.toLowerCase()}`}
                      />
                    )}
                    <p className="w-28 shrink-0 text-right whitespace-nowrap">
                      <span className="text-lg font-bold tabular-nums">{pct(s.current)}</span>{' '}
                      <span className="text-xs text-gray-600">(target {pct(s.target)})</span>
                    </p>
                  </li>
                ))}
              </ol>
            </>
          )}
        </div>
      </aside>
    </div>
  );
}
