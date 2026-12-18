import { useId, useRef, useState, type CSSProperties } from 'react';
import type { Explanation, Fact, Segment } from '../types';
import { StatusChip, StatusIcon, pct } from './status';

export type ExplainState = 'loading' | 'ready' | 'error';

interface Props {
  explanation: Explanation | null;
  state: ExplainState;
  facts: Fact[];
  topIssue: string | null;
  onRetry: () => void;
}

const TIP_WIDTH = 272;

function factTitle(fact: Fact): string {
  return fact.standard ? `${fact.label} (${fact.standard})` : fact.label;
}

function FactDetails({ fact }: { fact: Fact }) {
  const change = fact.change_2wk;
  return (
    <>
      <span className="flex items-start justify-between gap-2">
        <span className="font-semibold">{factTitle(fact)}</span>
        <StatusChip status={fact.status} />
      </span>
      <span className="mt-1 block">
        Now <strong className="tabular-nums">{pct(fact.value)}</strong> (target {pct(fact.target)})
      </span>
      {fact.value_2wk_ago != null && (
        <span className="block">
          2 weeks ago: <span className="tabular-nums">{pct(fact.value_2wk_ago)}</span>
          {change != null && change !== 0 && (
            <span className="text-gray-300">
              {' '}
              ({change < 0 ? 'down' : 'up'} {Math.abs(change)} points)
            </span>
          )}
        </span>
      )}
      {fact.other_days_value != null && (
        <span className="block">
          Other days: <span className="tabular-nums">{pct(fact.other_days_value)}</span>
        </span>
      )}
      {fact.scholars_below != null && (
        <span className="block">
          Scholars below target: <span className="tabular-nums">{fact.scholars_below}</span>
        </span>
      )}
      <span className="mt-1 block text-xs text-gray-400">Source fact {fact.id}</span>
    </>
  );
}

/** A number in the explanation, linked to the fact it came from. Hover or focus shows the fact. */
function FactRef({ text, fact }: { text: string; fact: Fact }) {
  const [style, setStyle] = useState<CSSProperties | null>(null);
  const ref = useRef<HTMLSpanElement>(null);
  const tipId = useId();

  const show = () => {
    const r = ref.current?.getBoundingClientRect();
    if (!r) return;
    const left = Math.max(8, Math.min(r.left + r.width / 2 - TIP_WIDTH / 2, window.innerWidth - TIP_WIDTH - 8));
    const above = r.top > 200;
    setStyle(
      above
        ? { left, top: r.top - 8, transform: 'translateY(-100%)' }
        : { left, top: r.bottom + 8 },
    );
  };
  const hide = () => setStyle(null);

  return (
    <>
      <span
        ref={ref}
        tabIndex={0}
        aria-describedby={tipId}
        onMouseEnter={show}
        onMouseLeave={hide}
        onFocus={show}
        onBlur={hide}
        onKeyDown={(e) => {
          if (e.key === 'Escape' && style) {
            e.stopPropagation();
            hide();
          }
        }}
        data-testid="fact-ref"
        className={`cursor-help rounded-sm font-semibold underline decoration-2 decoration-dotted underline-offset-4 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-gray-900 text-gray-900 decoration-gray-500`}
      >
        {text}
      </span>
      <span
        id={tipId}
        role="tooltip"
        style={{ ...(style ?? {}), width: TIP_WIDTH, position: 'fixed' }}
        className={`pointer-events-none z-50 rounded-lg bg-gray-900 p-3 text-sm leading-snug text-white shadow-xl ${
          style ? 'block' : 'hidden'
        }`}
      >
        <FactDetails fact={fact} />
      </span>
    </>
  );
}

function Segments({ segments, fallback, facts }: { segments?: Segment[]; fallback: string; facts: Fact[] }) {
  if (!segments || segments.length === 0) return <>{fallback}</>;
  return (
    <>
      {segments.map((seg, i) => {
        const fact = seg.fact_id ? facts.find((f) => f.id === seg.fact_id) : undefined;
        return fact ? <FactRef key={i} text={seg.text} fact={fact} /> : <span key={i}>{seg.text}</span>;
      })}
    </>
  );
}

function SourceLabel({ explanation }: { explanation: Explanation }) {
  const isAi = explanation.source === 'ai';
  const reason = explanation.meta?.fallback_reason;
  const title = isAi
    ? 'Written by AI from the numbers on this screen, then checked so every number matches.'
    : `Written from a fixed template using the numbers on this screen.${reason ? ` (${reason})` : ''}`;
  return (
    <span className="text-xs text-gray-500" title={title}>
      {isAi ? 'AI summary · checked against the numbers' : 'Auto-summary'}
    </span>
  );
}

function Skeleton() {
  return (
    <div className="mt-3 flex flex-col gap-2" aria-hidden="true">
      <div className="h-4 w-11/12 animate-pulse rounded bg-gray-200" />
      <div className="h-4 w-9/12 animate-pulse rounded bg-gray-200" />
      <div className="mt-4 h-16 w-full animate-pulse rounded-lg bg-gray-100" />
    </div>
  );
}

export function ExplainPanel({ explanation, state, facts, topIssue, onRetry }: Props) {
  const allClear = topIssue == null;

  return (
    <section
      aria-labelledby="explain-heading"
      aria-busy={state === 'loading'}
      data-testid="explain"
      className="flex min-h-0 flex-col rounded-xl border border-gray-200 bg-white px-5 py-3 shadow-sm"
    >
      <div className="flex items-baseline justify-between gap-2">
        <h2 id="explain-heading" className="text-base font-semibold text-gray-900">
          Why, and what next
        </h2>
        {state === 'ready' && explanation && <SourceLabel explanation={explanation} />}
      </div>

      {allClear && (
        <p className="mt-2 flex items-center gap-2 text-lg font-semibold text-ok-ink" data-testid="all-clear">
          <StatusIcon status="green" className="h-6 w-6" />
          Nothing needs fixing right now.
        </p>
      )}

      {state === 'loading' && (
        <>
          <p className="sr-only" role="status">
            Loading the explanation…
          </p>
          <Skeleton />
        </>
      )}

      {state === 'error' && (
        <div className="mt-3 text-sm text-gray-700">
          <p>The explanation could not load. The numbers on the left are still current.</p>
          <button
            type="button"
            onClick={onRetry}
            className="mt-2 rounded-md border border-gray-300 px-3 py-1 text-sm font-medium hover:bg-gray-50 focus-visible:outline-2 focus-visible:outline-gray-900"
          >
            Try again
          </button>
        </div>
      )}

      {state === 'ready' && explanation && (
        <div className="mt-2 flex min-h-0 flex-1 flex-col gap-3">
          <div>
            <h3 className="text-xs font-bold tracking-wider text-gray-500 uppercase">Why</h3>
            <p className="mt-1 text-lg leading-relaxed text-gray-900" data-testid="explain-why">
              <Segments segments={explanation.why_segments} fallback={explanation.why} facts={facts} />
            </p>
          </div>
          <div className="rounded-lg border-l-4 border-gray-900 bg-gray-50 px-4 py-3">
            <h3 className="flex items-center gap-1.5 text-xs font-bold tracking-wider text-gray-700 uppercase">
              <svg viewBox="0 0 20 20" className="h-4 w-4" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth={2.4}>
                <path d="M4 10h11M11 5.5l4.5 4.5-4.5 4.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              {allClear ? 'Next step' : 'Do this next'}
            </h3>
            <p className="mt-1 text-lg leading-snug font-semibold text-gray-900" data-testid="explain-next">
              <Segments segments={explanation.next_step_segments} fallback={explanation.next_step} facts={facts} />
            </p>
          </div>
        </div>
      )}
    </section>
  );
}
