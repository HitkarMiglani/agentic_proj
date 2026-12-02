import { AlertCircle, CheckCircle2, FileText, Info, TriangleAlert } from "lucide-react";
import { useId, type ReactNode } from "react";

export function BrandMark() {
  return (
    <span
      className="grid size-[34px] shrink-0 place-items-center rounded-lg border border-brass/45 bg-rail-elevated text-paper"
      aria-hidden="true"
    >
      <FileText size={17} strokeWidth={1.6} />
    </span>
  );
}

export function Field({
  label,
  help,
  error,
  children,
}: {
  label: string;
  help?: string;
  error?: string;
  children: (props: { id: string; "aria-describedby"?: string; "aria-invalid"?: boolean }) => ReactNode;
}) {
  const id = useId();
  const noteId = `${id}-note`;
  const note = error ?? help;
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-[13.5px] font-medium leading-5 text-ink">
        {label}
      </label>
      {children({ id, "aria-describedby": note ? noteId : undefined, "aria-invalid": error ? true : undefined })}
      {note && (
        <span id={noteId} className={`block text-[13.5px] leading-[19px] ${error ? "text-err" : "text-muted"}`}>
          {note}
        </span>
      )}
    </div>
  );
}

export function PageHead({
  eyebrow,
  title,
  sub,
  actions,
}: {
  eyebrow?: string;
  title: string;
  sub?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="mb-7 flex flex-col items-start justify-between gap-4 border-b border-line pb-6 sm:flex-row sm:items-end">
      <div className="min-w-0">
        {eyebrow && <div className="mb-1.5 text-[12.5px] font-medium tracking-[0.02em] text-teal">{eyebrow}</div>}
        <h1>{title}</h1>
        {sub && <p className="mt-1.5 max-w-[62ch] text-[15px] leading-[22px] text-muted">{sub}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
    </header>
  );
}

const BANNER_STYLE = {
  ok: { Icon: CheckCircle2, cls: "bg-ok-bg text-ok border-ok-line" },
  warn: { Icon: TriangleAlert, cls: "bg-warn-bg text-warn border-warn-line" },
  err: { Icon: AlertCircle, cls: "bg-err-bg text-err border-err-line" },
  info: { Icon: Info, cls: "bg-brass-100 text-ink border-brass-200" },
};

export function Banner({
  tone,
  action,
  children,
}: {
  tone: "ok" | "warn" | "err" | "info";
  action?: ReactNode;
  children: ReactNode;
}) {
  const { Icon, cls } = BANNER_STYLE[tone];
  return (
    <div
      className={`mb-6 flex items-start justify-between gap-3 rounded-xl border px-4 py-3 text-sm leading-5 ${cls}`}
      role={tone === "err" ? "alert" : "status"}
    >
      <div className="flex items-start gap-2.5">
        <Icon size={18} strokeWidth={1.7} className="mt-0.5 shrink-0" />
        <div>{children}</div>
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

export function Skeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="h-[18px] rounded-lg bg-paper-recessed" style={{ width: `${Math.max(40, 92 - i * 14)}%` }} />
      ))}
    </div>
  );
}

export function Empty({ icon, text, action }: { icon: ReactNode; text: string; action?: ReactNode }) {
  return (
    <div className="rounded-[14px] border border-dashed border-line-strong bg-card px-6 py-12 text-center text-muted">
      <div className="mb-3.5 inline-grid size-12 place-items-center rounded-xl bg-paper text-teal">{icon}</div>
      <p className={action ? "mb-4" : ""}>{text}</p>
      {action}
    </div>
  );
}
