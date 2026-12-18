import type { ClassStatus, Status } from '../types';

// Status is always shown as color + icon + word, never color alone.
interface StatusMeta {
  label: string;
  text: string; // accent text on white
  ink: string; // dark text for soft backgrounds
  soft: string; // light background tint
  border: string;
  hex: string; // for SVG strokes/fills
}

export const STATUS_META: Record<Status, StatusMeta> = {
  green: {
    label: 'On track',
    text: 'text-ok',
    ink: 'text-ok-ink',
    soft: 'bg-ok-soft',
    border: 'border-ok',
    hex: '#15803d',
  },
  yellow: {
    label: 'Watch',
    text: 'text-watch',
    ink: 'text-watch-ink',
    soft: 'bg-watch-soft',
    border: 'border-watch',
    hex: '#b45309',
  },
  red: {
    label: 'Off track',
    text: 'text-off',
    ink: 'text-off-ink',
    soft: 'bg-off-soft',
    border: 'border-off',
    hex: '#b91c1c',
  },
};

export function classStatusToStatus(status: ClassStatus): Status {
  if (status === 'losing') return 'red';
  if (status === 'watch') return 'yellow';
  return 'green';
}

export const pct = (n: number | null | undefined): string => (n == null ? '–' : `${n}%`);

interface IconProps {
  status: Status;
  className?: string;
  /** Visible color override, e.g. "text-white" inside a filled cell. */
  colorClass?: string;
  title?: string;
}

/** Check (green), triangle with "!" (yellow), down arrow (red). */
export function StatusIcon({ status, className = 'h-4 w-4', colorClass, title }: IconProps) {
  const color = colorClass ?? STATUS_META[status].text;
  const common = {
    className: `${className} ${color} shrink-0`,
    viewBox: '0 0 20 20',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 2.2,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    role: title ? 'img' : undefined,
    'aria-hidden': title ? undefined : true,
    'aria-label': title,
  };
  if (status === 'green') {
    return (
      <svg {...common}>
        <circle cx="10" cy="10" r="8.2" />
        <path d="M6.2 10.3l2.6 2.6 5-5.4" />
      </svg>
    );
  }
  if (status === 'yellow') {
    return (
      <svg {...common}>
        <path d="M10 2.6l8 14.2H2z" />
        <path d="M10 8v4" />
        <path d="M10 14.6v.1" strokeWidth={2.6} />
      </svg>
    );
  }
  return (
    <svg {...common}>
      <circle cx="10" cy="10" r="8.2" />
      <path d="M10 5.6v8.4M6.4 10.6L10 14.2l3.6-3.6" />
    </svg>
  );
}

export function StatusChip({
  status,
  size = 'sm',
  label,
}: {
  status: Status;
  size?: 'sm' | 'md';
  label?: string;
}) {
  const m = STATUS_META[status];
  const sizing = size === 'md' ? 'px-3 py-1 text-sm' : 'px-2 py-0.5 text-xs';
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full font-semibold whitespace-nowrap ${m.soft} ${m.ink} ${sizing}`}
    >
      <StatusIcon status={status} className={size === 'md' ? 'h-4 w-4' : 'h-3.5 w-3.5'} colorClass={m.ink} />
      {label ?? m.label}
    </span>
  );
}
