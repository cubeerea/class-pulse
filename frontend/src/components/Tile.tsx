import type { Fact, SparkPoint, Tile as TileData, TileFlag, TileMetric } from '../types';
import { Sparkline } from './Sparkline';
import { STATUS_META, StatusChip, StatusIcon, pct } from './status';

interface Props {
  tile: TileData;
  facts: Fact[];
  onOpen: (factId: string) => void;
}

const toSpark = (points: SparkPoint[] | undefined) =>
  (points ?? []).map((p) => ({ label: `Week of ${p.week}`, value: p.value }));

/** Flags like "Fractions (4.NF.B.3): 61%" get their target appended so every number shows one. */
function flagText(flag: TileFlag, facts: Fact[]): string {
  const fact = facts.find((f) => f.id === flag.fact_id);
  if (fact && /\d+%\s*$/.test(flag.text) && !/target/i.test(flag.text)) {
    return `${flag.text} (target ${fact.target}%)`;
  }
  return flag.text;
}

function MetricValue({ metric, size }: { metric: TileMetric; size: 'lg' | 'md' }) {
  return (
    <p className="flex items-baseline gap-1.5 whitespace-nowrap">
      <span className={`font-bold tracking-tight tabular-nums ${size === 'lg' ? 'text-4xl' : 'text-2xl'}`}>
        {pct(metric.value)}
      </span>{' '}
      <span className="text-sm text-gray-600">(target {pct(metric.target)})</span>
    </p>
  );
}

const RANK = { green: 0, yellow: 1, red: 2 } as const;

/**
 * When a subject's average is on target but a standard inside it is not, a plain
 * "Off track" chip next to "80% (target 80%)" reads as a contradiction. Say why instead.
 */
function chipLabel(tile: TileData): string | undefined {
  if (tile.metrics.length !== 1 || tile.status === 'green') return undefined;
  const metric = tile.metrics[0];
  if (!metric || RANK[metric.status] >= RANK[tile.status]) return undefined;
  const n = tile.flags.filter((f) => f.status === tile.status).length;
  const noun = n === 1 ? 'standard' : 'standards';
  return tile.status === 'red' ? `${n} ${noun} off track` : `${n} ${noun} to watch`;
}

export function Tile({ tile, facts, onOpen }: Props) {
  const twoMetrics = tile.metrics.length > 1;
  const secondary = tile.sparkline_secondary;
  // A flag that repeats a metric already shown big in this tile adds nothing.
  const shown = new Set(tile.metrics.map((m) => m.fact_id));
  const flags = tile.flags.filter((f) => !shown.has(f.fact_id));

  return (
    <button
      type="button"
      onClick={() => onOpen(tile.drill_fact_id)}
      data-testid={`tile-${tile.key}`}
      className={`group flex h-full min-h-0 flex-col rounded-xl border bg-white px-4 py-3 text-left shadow-sm transition hover:shadow-md ${
        tile.status === 'green' ? 'border-gray-200 hover:border-gray-400' : `border-2 ${STATUS_META[tile.status].border}`
      } focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-gray-900`}
    >
      <span className="flex w-full items-center justify-between gap-2">
        <span className="text-base font-semibold text-gray-900">{tile.title}</span>
        <StatusChip status={tile.status} label={chipLabel(tile)} />
      </span>

      {!twoMetrics && tile.metrics[0] && (
        <span className="mt-1 flex w-full items-center justify-between gap-3">
          <MetricValue metric={tile.metrics[0]} size="lg" />
          <Sparkline
            data={toSpark(tile.sparkline)}
            target={tile.metrics[0].target}
            status={tile.metrics[0].status}
            width={124}
            height={46}
            name={tile.metrics[0].label}
            interactive
          />
        </span>
      )}

      {twoMetrics && (
        <span className="mt-1 flex w-full flex-col gap-0.5">
          {tile.metrics.map((m, i) => {
            const spark = i === 0 ? tile.sparkline : secondary;
            return (
              <span key={m.fact_id} className="flex w-full items-center justify-between gap-2">
                <span className="flex min-w-0 items-baseline gap-2">
                  <span className="flex w-24 shrink-0 items-center gap-1 text-sm text-gray-700">
                    <StatusIcon status={m.status} className="h-3.5 w-3.5" />
                    {m.label}
                  </span>
                  <MetricValue metric={m} size="md" />
                </span>
                {spark && spark.length > 0 && (
                  <Sparkline
                    data={toSpark(spark)}
                    target={m.target}
                    status={m.status}
                    width={96}
                    height={30}
                    name={m.label}
                    interactive
                  />
                )}
              </span>
            );
          })}
        </span>
      )}

      <span className="mt-auto flex w-full items-end justify-between gap-2 pt-1">
        <span className="flex min-w-0 flex-col gap-0.5">
          {flags.length === 0 ? (
            tile.status === 'green' && <span className="text-sm text-gray-500">Nothing flagged.</span>
          ) : (
            flags.slice(0, 2).map((f) => (
              <span key={`${f.fact_id}-${f.text}`} className="flex items-start gap-1.5 text-sm leading-tight font-medium text-gray-900">
                <StatusIcon status={f.status} className="mt-px h-4 w-4" />
                <span className="line-clamp-2">{flagText(f, facts)}</span>
              </span>
            ))
          )}
        </span>
        <span className="shrink-0 text-xs font-medium text-gray-500 group-hover:text-gray-900">
          See scholars <span aria-hidden="true">→</span>
        </span>
      </span>
    </button>
  );
}
