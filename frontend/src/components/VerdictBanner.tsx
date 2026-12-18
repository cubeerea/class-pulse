import type { ReactNode } from 'react';
import type { ClassInfo, Context, Verdict } from '../types';
import { STATUS_META, StatusIcon, classStatusToStatus } from './status';

interface Props {
  verdict: Verdict;
  classInfo: ClassInfo;
  context: Context;
  /** Rendered in the top-right corner (the Demo menu). */
  corner?: ReactNode;
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "2026-12-11" -> "Dec 11, 2026", parsed as a calendar date (no timezone shift). */
export function formatAsOf(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return iso;
  const month = MONTHS[Number(m[2]) - 1];
  return month ? `${month} ${Number(m[3])}, ${m[1]}` : iso;
}

export function VerdictBanner({ verdict, classInfo, context, corner }: Props) {
  const status = classStatusToStatus(verdict.status);
  const meta = STATUS_META[status];
  // "WINNING in Math" would read as "only winning in Math", so the area is shown
  // only when the class is not winning.
  const showArea = verdict.area != null && verdict.status !== 'winning';

  return (
    <section
      aria-labelledby="verdict-heading"
      data-testid="verdict"
      className={`flex items-center gap-5 rounded-xl border-l-[10px] bg-white py-3 pr-4 pl-5 shadow-sm ${meta.border}`}
    >
      <StatusIcon status={status} className="h-14 w-14" />
      <div className="min-w-0 flex-1">
        <h1 id="verdict-heading" className="text-5xl leading-none font-black tracking-tight">
          <span className={meta.text}>{verdict.word}</span>
          {showArea && <span className="text-gray-900"> in {verdict.area}</span>}
        </h1>
        <p className="mt-2 text-xl leading-snug text-gray-700">{verdict.line}</p>
      </div>
      <div className="flex shrink-0 flex-col items-end gap-2 self-start">
        {corner}
        <p className="text-right text-xs leading-tight text-gray-500">
          {classInfo.name} · {classInfo.teacher_name}
          <br />
          {context.class_size} scholars · as of {formatAsOf(context.as_of)}
        </p>
      </div>
    </section>
  );
}
