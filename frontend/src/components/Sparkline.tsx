import { Line, LineChart, ReferenceLine, Tooltip, YAxis } from 'recharts';
import type { Status } from '../types';
import { STATUS_META } from './status';

export interface SparkDatum {
  label: string;
  value: number | null;
}

interface Props {
  data: SparkDatum[];
  target: number;
  status: Status;
  width: number;
  height: number;
  /** What the line measures, for the screen-reader description. */
  name: string;
  /** Show a hover tooltip with the week and value. */
  interactive?: boolean;
}

const LINE = '#6b7280'; // de-emphasis gray; the latest point carries the status accent
const TARGET = '#9ca3af';

interface DotProps {
  cx?: number;
  cy?: number;
  index?: number;
}

interface TipProps {
  active?: boolean;
  payload?: ReadonlyArray<{ payload?: SparkDatum }>;
}

function SparkTooltip({ active, payload }: TipProps) {
  const d = payload?.[0]?.payload;
  if (!active || !d) return null;
  return (
    <div className="rounded bg-gray-900 px-2 py-1 text-xs font-medium whitespace-nowrap text-white shadow">
      {d.label}: {d.value == null ? 'no data' : `${d.value}%`}
    </div>
  );
}

/** A small trend line with a dashed target line. No axes; numbers live beside it. */
export function Sparkline({ data, target, status, width, height, name, interactive = false }: Props) {
  const values = data.map((d) => d.value).filter((v): v is number => v != null);
  const lo = Math.min(target, ...values);
  const hi = Math.max(target, ...values);
  const pad = Math.max(3, (hi - lo) * 0.15);
  const last = data.length - 1;
  const accent = STATUS_META[status].hex;
  const description = `${name}, last ${data.length} weeks: ${data
    .map((d) => (d.value == null ? 'no data' : `${d.value}%`))
    .join(', ')}. Target ${target}%.`;

  const renderDot = ({ cx, cy, index }: DotProps) => {
    if (index !== last || cx == null || cy == null) return <g key={`d${index ?? 0}`} />;
    return <circle key={`d${index}`} cx={cx} cy={cy} r={3.5} fill={accent} stroke="#fff" strokeWidth={1.5} />;
  };

  return (
    <div role="img" aria-label={description} className="shrink-0" style={{ width, height }}>
      <LineChart width={width} height={height} data={data} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
        <YAxis hide domain={[lo - pad, hi + pad]} />
        <ReferenceLine y={target} stroke={TARGET} strokeDasharray="3 3" strokeWidth={1} ifOverflow="extendDomain" />
        {interactive && (
          <Tooltip
            content={<SparkTooltip />}
            cursor={{ stroke: '#d1d5db', strokeWidth: 1 }}
            isAnimationActive={false}
            allowEscapeViewBox={{ x: true, y: true }}
            reverseDirection={{ x: true, y: true }}
            wrapperStyle={{ zIndex: 30 }}
          />
        )}
        <Line
          type="linear"
          dataKey="value"
          stroke={LINE}
          strokeWidth={2}
          dot={renderDot}
          activeDot={interactive ? { r: 4, fill: LINE, stroke: '#fff' } : false}
          isAnimationActive={false}
          connectNulls
        />
      </LineChart>
    </div>
  );
}
