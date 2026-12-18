import type { HeatCell, HeatRow, Heatmap as HeatmapData, Status } from '../types';
import { STATUS_META, StatusIcon } from './status';

interface Props {
  heatmap: HeatmapData;
  onOpen: (factId: string) => void;
}

// Severity ramp: green recedes, yellow is mid, red is solid so problems pop.
const CELL: Record<Status, string> = {
  green: 'bg-ok-soft text-ok-ink',
  yellow: 'bg-watch-cell text-watch-ink',
  red: 'bg-off-cell text-white',
};
const CELL_ICON: Record<Status, string> = {
  green: 'text-ok-ink',
  yellow: 'text-watch-ink',
  red: 'text-white',
};

const SUBJECT_NAMES: Record<string, string> = { math: 'Math', reading: 'Reading' };
const subjectName = (s: string): string => SUBJECT_NAMES[s] ?? s.charAt(0).toUpperCase() + s.slice(1);

function groupBySubject(rows: HeatRow[]): Array<[string, HeatRow[]]> {
  const groups = new Map<string, HeatRow[]>();
  for (const row of rows) {
    const list = groups.get(row.subject) ?? [];
    list.push(row);
    groups.set(row.subject, list);
  }
  return [...groups.entries()];
}

function Cell({ row, cell, onOpen }: { row: HeatRow; cell: HeatCell; onOpen: (id: string) => void }) {
  if (cell.value == null || cell.status == null) {
    return (
      <div role="cell" className="flex items-center justify-center rounded bg-gray-100 text-xs text-gray-500">
        No quiz
      </div>
    );
  }
  const status = cell.status;
  const content = (
    <>
      {status !== 'green' && <StatusIcon status={status} className="h-3.5 w-3.5" colorClass={CELL_ICON[status]} />}
      <span className="tabular-nums">{cell.value}%</span>
    </>
  );
  const base = `flex h-full w-full items-center justify-center gap-1 rounded text-sm font-semibold ${CELL[status]}`;
  const description = `${row.label} (${row.standard}), week of ${cell.week}: ${cell.value}%, ${STATUS_META[status].label.toLowerCase()}`;

  if (status === 'green') {
    return (
      <div role="cell" className={base} title={description}>
        {content}
      </div>
    );
  }
  return (
    <div role="cell" className="min-h-0">
      <button
        type="button"
        onClick={() => onOpen(row.fact_id)}
        aria-label={`${description}. Show scholars.`}
        title={`${description}. Click to see scholars.`}
        data-testid="heatmap-cell-button"
        className={`${base} cursor-pointer ring-gray-900 ring-offset-1 hover:ring-2 focus-visible:ring-3 focus-visible:outline-none`}
      >
        {content}
      </button>
    </div>
  );
}

function Legend() {
  return (
    <ul className="flex items-center gap-3 text-xs text-gray-600" aria-label="Color key">
      {(['green', 'yellow', 'red'] as const).map((s) => (
        <li key={s} className="flex items-center gap-1 whitespace-nowrap">
          <span className={`inline-flex h-4 w-5 items-center justify-center rounded-sm ${CELL[s]}`}>
            {s !== 'green' && <StatusIcon status={s} className="h-3 w-3" colorClass={CELL_ICON[s]} />}
          </span>
          {STATUS_META[s].label}
        </li>
      ))}
    </ul>
  );
}

export function Heatmap({ heatmap, onOpen }: Props) {
  const groups = groupBySubject(heatmap.rows);
  const cols = `minmax(220px, 2.2fr) repeat(${heatmap.weeks.length}, minmax(0, 1fr))`;
  const hasClickable = heatmap.rows.some((r) => r.cells.some((c) => c.status === 'red' || c.status === 'yellow'));

  return (
    <section
      aria-labelledby="heatmap-heading"
      data-testid="heatmap"
      className="flex min-h-0 flex-col rounded-xl border border-gray-200 bg-white px-4 py-3 shadow-sm"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <h2 id="heatmap-heading" className="text-base font-semibold whitespace-nowrap text-gray-900">
            Where: quiz scores by standard
          </h2>
          <p className="text-xs text-gray-600">
            Last {heatmap.weeks.length} weeks · target {heatmap.target}%
            {hasClickable ? ' · click a red or yellow cell to see scholars' : ''}
          </p>
        </div>
        <Legend />
      </div>

      <div role="table" aria-labelledby="heatmap-heading" className="mt-2 flex min-h-0 flex-1 flex-col gap-[3px]">
        <div role="row" className="grid gap-[3px]" style={{ gridTemplateColumns: cols }}>
          <div role="columnheader" className="text-xs font-medium text-gray-500">
            Standard
          </div>
          {heatmap.weeks.map((w) => (
            <div key={w} role="columnheader" className="text-center text-xs font-medium text-gray-500">
              {w}
            </div>
          ))}
        </div>
        {groups.map(([subject, rows]) => (
          <div key={subject} role="rowgroup" className="flex min-h-0 flex-1 flex-col gap-[3px]">
            <div role="row" className="pt-0.5">
              <div role="rowheader" className="text-[11px] font-bold tracking-wider text-gray-500 uppercase">
                {subjectName(subject)}
              </div>
            </div>
            {rows.map((row) => (
              <div
                key={row.fact_id}
                role="row"
                className="grid max-h-10 min-h-6 flex-1 gap-[3px]"
                style={{ gridTemplateColumns: cols }}
              >
                <div role="rowheader" className="flex min-w-0 items-center gap-1.5 pr-1">
                  <span className="truncate text-sm font-medium text-gray-900">{row.label}</span>
                  <span className="shrink-0 text-xs text-gray-500">{row.standard}</span>
                </div>
                {row.cells.map((cell) => (
                  <Cell key={cell.week} row={row} cell={cell} onOpen={onOpen} />
                ))}
              </div>
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}
