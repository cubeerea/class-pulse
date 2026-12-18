import { useEffect, useId, useRef, useState } from 'react';
import { fetchScenarios } from '../api';
import type { ScenarioInfo } from '../types';

interface Props {
  current: string;
  onSelect: (name: string) => void | Promise<void>;
  busy?: boolean;
}

export const humanize = (name: string): string => {
  const s = name.replace(/_/g, ' ');
  return s.charAt(0).toUpperCase() + s.slice(1);
};

/** Small corner menu for reviewers to flip between demo scenarios. */
export function DemoMenu({ current, onSelect, busy = false }: Props) {
  const [open, setOpen] = useState(false);
  const [scenarios, setScenarios] = useState<ScenarioInfo[] | null>(null);
  const [error, setError] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const toggleRef = useRef<HTMLButtonElement>(null);
  const menuId = useId();

  useEffect(() => {
    if (!open || scenarios) return;
    let cancelled = false;
    fetchScenarios()
      .then((list) => {
        if (!cancelled) setScenarios(list.scenarios);
      })
      .catch(() => {
        if (!cancelled) setError(true);
      });
    return () => {
      cancelled = true;
    };
  }, [open, scenarios]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setOpen(false);
        toggleRef.current?.focus();
      }
    };
    const onClick = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener('keydown', onKey);
    document.addEventListener('mousedown', onClick);
    return () => {
      document.removeEventListener('keydown', onKey);
      document.removeEventListener('mousedown', onClick);
    };
  }, [open]);

  const choose = async (name: string) => {
    setOpen(false);
    toggleRef.current?.focus();
    if (name !== current) await onSelect(name);
  };

  return (
    <div ref={rootRef} className="relative" data-testid="demo-menu">
      <button
        ref={toggleRef}
        type="button"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((o) => !o)}
        className="inline-flex items-center gap-1 rounded-md border border-gray-300 bg-white px-2 py-0.5 text-xs font-medium text-gray-600 hover:bg-gray-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gray-900"
      >
        {busy ? 'Loading…' : `Demo: ${humanize(current)}`}
        <svg viewBox="0 0 20 20" className="h-3 w-3" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth={2.5}>
          <path d="M5 8l5 5 5-5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      {open && (
        <div
          id={menuId}
          className="animate-fade-in absolute top-full right-0 z-50 mt-1 w-80 rounded-lg border border-gray-200 bg-white p-2 shadow-xl"
        >
          <p className="px-2 pt-1 pb-2 text-xs text-gray-500">Demo only: switch the made-up class data.</p>
          {error && <p className="px-2 py-1 text-sm text-off">Could not load scenarios.</p>}
          {!scenarios && !error && <p className="px-2 py-1 text-sm text-gray-500">Loading…</p>}
          {scenarios && (
            <ul className="max-h-80 overflow-y-auto">
              {scenarios.map((s) => {
                const selected = s.name === current;
                return (
                  <li key={s.name}>
                    <button
                      type="button"
                      aria-pressed={selected}
                      onClick={() => void choose(s.name)}
                      className={`flex w-full flex-col items-start rounded-md px-2 py-1.5 text-left hover:bg-gray-100 focus-visible:outline-2 focus-visible:outline-gray-900 ${
                        selected ? 'bg-gray-100' : ''
                      }`}
                    >
                      <span className="flex items-center gap-1 text-sm font-semibold text-gray-900">
                        {selected && (
                          <svg viewBox="0 0 20 20" className="h-3.5 w-3.5" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth={3}>
                            <path d="M4.5 10.5l3.5 3.5 7.5-8" strokeLinecap="round" strokeLinejoin="round" />
                          </svg>
                        )}
                        {humanize(s.name)}
                      </span>
                      {s.description && <span className="text-xs text-gray-600">{s.description}</span>}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
