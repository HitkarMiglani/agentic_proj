import { Ban, Check, ChevronDown, ChevronUp, Download, Pin, PinOff, Plus, RefreshCw, RotateCcw, ShieldCheck, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { api, saveBlob } from "../api";
import { Banner, PageHead, Skeleton } from "../components/ui";
import type { Bullet, Resume, Snapshot } from "../types";

type Tab = "bullets" | "coverage" | "gaps";
const CHECKS: Record<string, string> = {
  V1: "Numbers match",
  V2: "No new tools",
  V3: "Same action",
  V4: "Fits lines",
};

function contactHref(value: string): string | null {
  if (/^https?:\/\//.test(value)) return value;
  if (value.includes("@")) return `mailto:${value}`;
  if (/^[+(0]/.test(value)) return `tel:${value.replace(/\s/g, "")}`;
  return null;
}

function ResumePage({ s }: { s: Snapshot }) {
  const h = s.header;
  const contacts = [h.headline, h.location, h.email, h.phone].filter(Boolean);
  return (
    <article className="resume-page" aria-label="Resume preview, text version">
      <h2>{h.name}</h2>
      <p className="contacts">
        {contacts.map((c, i) => {
          const href = contactHref(c);
          return (
            <span key={c}>
              {i > 0 && " | "}
              {href ? <a href={href}>{c.replace(/^https?:\/\/(www\.)?/, "")}</a> : c}
            </span>
          );
        })}
      </p>
      {s.education.length > 0 && <h4>Education</h4>}
      {s.education.map((e) => (
        <div key={e.institution + e.degree}>
          <div className="head">
            <span>
              {e.institution}, <span className="font-normal">{e.degree}</span>
            </span>
            <span>{e.period}</span>
          </div>
          {e.details && (
            <ul>
              <li>{e.details}</li>
            </ul>
          )}
        </div>
      ))}
      {s.skills.length > 0 && (
        <>
          <h4>Skill-Set</h4>
          {s.skills.map((l) => (
            <p key={l.group}>
              <strong>{l.group}:</strong> {l.names.join(", ")}
            </p>
          ))}
        </>
      )}
      {(
        [
          ["role", "Experience"],
          ["project", "Projects"],
        ] as const
      ).map(([kind, title]) => {
        const groups = s.groups.filter((g) => g.kind === kind);
        return (
          groups.length > 0 && (
            <div key={kind}>
              <h4>{title}</h4>
              {groups.map((g) => (
                <div key={`${g.title}-${g.org}`} className="group">
                  <div className="head">
                    <span>{g.org || g.title}</span>
                    <span>{g.period}</span>
                  </div>
                  {g.org && <div>{g.title}</div>}
                  <ul>
                    {g.bullets.map((b) => (
                      <li key={b.id}>{b.text}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )
        );
      })}
      {s.sections.map((sec) => (
        <div key={sec.title}>
          <h4>{sec.title}</h4>
          <ul>
            {sec.items.map((i) => (
              <li key={i}>{i}</li>
            ))}
          </ul>
        </div>
      ))}
    </article>
  );
}

function BulletCard({
  b,
  pinned,
  excluded,
  onPin,
  onExclude,
}: {
  b: Bullet;
  pinned: boolean;
  excluded: boolean;
  onPin: () => void;
  onExclude: () => void;
}) {
  const [open, setOpen] = useState(false);
  const primaryMatch = b.covers[0]?.requirement ?? b.closest_requirement?.requirement;

  const stateCls = pinned
    ? "bg-brass-100 border-brass-200 border-l-brass"
    : excluded
      ? "bg-card-subtle border-line border-l-transparent opacity-70"
      : "bg-card border-line border-l-transparent";

  return (
    <article className={`space-y-2.5 rounded-xl border border-l-[3px] p-4 shadow-xs transition ${stateCls}`}>
      {(pinned || excluded || primaryMatch) && (
        <div className="flex flex-wrap items-center gap-1.5">
          {pinned && (
            <span className="badge badge-indexed">
              <Pin size={12} strokeWidth={2} /> Pinned
            </span>
          )}
          {excluded && (
            <span className="badge badge-warn">
              <Ban size={12} strokeWidth={2} /> Left out
            </span>
          )}
          {primaryMatch && (
            <span className="badge badge-teal max-w-full truncate" title={primaryMatch}>
              {primaryMatch.length > 48 ? `${primaryMatch.slice(0, 48)}…` : primaryMatch}
            </span>
          )}
        </div>
      )}

      <p className={`text-[14.5px] leading-[22px] ${excluded ? "text-muted line-through" : "text-ink"}`}>{b.text}</p>

      <div className="flex flex-wrap gap-1.5">
        {Object.entries(b.validators).map(([k, ok]) => (
          <span key={k} className={`badge ${ok ? "badge-ok" : "badge-warn"}`} title={`${k}: ${CHECKS[k]}`}>
            {ok ? <Check size={12} strokeWidth={2} /> : <TriangleAlert size={12} strokeWidth={2} />} {CHECKS[k]}
          </span>
        ))}
      </div>

      {open && (
        <div className={`space-y-2 rounded-lg border border-line-subtle p-3 text-sm ${pinned ? "bg-white/70" : "bg-card-subtle"}`}>
          <p className="text-xs text-muted">{b.source === "original" ? "Your wording, unchanged:" : "Reworded from your record:"}</p>
          <p className="border-l-2 border-line-strong pl-3 italic text-muted">{b.original}</p>
          <p className="text-xs">
            {b.covers.length
              ? `Covers: ${b.covers.map((c) => c.requirement).join("; ")}`
              : `Closest requirement: ${b.closest_requirement?.requirement ?? "none"}`}
          </p>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line-subtle pt-2.5">
        <button className="btn btn-ghost btn-sm" type="button" onClick={() => setOpen(!open)} aria-expanded={open}>
          {open ? <ChevronUp size={15} strokeWidth={1.6} /> : <ChevronDown size={15} strokeWidth={1.6} />}
          {open ? "Hide why" : "Why this line"}
        </button>

        <div className="flex items-center gap-1">
          <button className="btn btn-ghost btn-sm" type="button" onClick={onPin} aria-pressed={pinned}>
            {pinned ? <PinOff size={15} strokeWidth={1.6} /> : <Pin size={15} strokeWidth={1.6} />}
            {pinned ? "Unpin" : "Keep"}
          </button>
          <button className="btn btn-ghost btn-sm" type="button" onClick={onExclude} aria-pressed={excluded}>
            <Ban size={15} strokeWidth={1.6} /> {excluded ? "Allow again" : "Leave out"}
          </button>
        </div>
      </div>
    </article>
  );
}

export function Workspace() {
  const { id } = useParams();
  const [resume, setResume] = useState<Resume>();
  const [error, setError] = useState<string>();
  const [tab, setTab] = useState<Tab>("bullets");
  const [pins, setPins] = useState<Set<number>>(new Set());
  const [excludes, setExcludes] = useState<Set<number>>(new Set());
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.get<Resume>(`/resumes/${id}`).then(setResume, (e: Error) => setError(e.message));
  }, [id]);

  const toggle = (set: Set<number>, apply: (s: Set<number>) => void, fact: number, other: Set<number>, clear: (s: Set<number>) => void) => {
    const next = new Set(set);
    if (next.has(fact)) next.delete(fact);
    else {
      next.add(fact);
      const o = new Set(other);
      o.delete(fact);
      clear(o);
    }
    apply(next);
  };

  const regenerate = async () => {
    if (!resume) return;
    setBusy(true);
    try {
      setResume(await api.post<Resume>(`/jobs/${resume.job_id}/resumes`, { pins: [...pins], excludes: [...excludes] }));
      toast.success("A new version is ready.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  const download = async () => {
    if (!resume) return;
    try {
      saveBlob(await api.blob(`/resumes/${resume.id}/pdf`), `resume-${resume.id}.pdf`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  if (error) return <Banner tone="err">{error}</Banner>;
  if (!resume) return <Skeleton rows={6} />;

  const s = resume.snapshot;
  const total = s.requirements.length;
  const covered = Math.round((resume.coverage / 100) * total);
  const bullets = s.groups.flatMap((g) => g.bullets);
  const gaps = s.coverage.gaps;
  const hasPending = pins.size > 0 || excludes.size > 0;

  return (
    <>
      <PageHead
        eyebrow="Workspace"
        title="Your resume"
        sub="Nothing here is invented. Every line comes from your record."
        actions={
          <>
            <button className="btn btn-secondary" onClick={regenerate} disabled={busy}>
              <RefreshCw size={17} strokeWidth={1.6} /> {busy ? "Rebuilding" : "Regenerate"}
            </button>
            <button className="btn btn-primary" onClick={download}>
              <Download size={17} strokeWidth={1.6} /> Download PDF
            </button>
          </>
        }
      />

      <div className="mb-5 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-line bg-card px-4 py-3 shadow-xs">
        <div className="flex flex-wrap items-center gap-2">
          <span className="badge badge-indexed tabular-nums">Version {resume.version}</span>
          <span className="badge badge-teal tabular-nums">
            Requirements covered: {covered} of {total} ({resume.coverage.toFixed(0)}%)
          </span>
          {s.ats_text_recoverable && (
            <span className="badge badge-ok">
              <ShieldCheck size={13} strokeWidth={2} /> ATS text verified
            </span>
          )}
        </div>
        <Link to={`/jobs/${resume.job_id}`} className="btn btn-ghost btn-sm">
          View job requirements
        </Link>
      </div>

      {!s.ats_text_recoverable && (
        <Banner tone="warn">Some text may not be readable by applicant tracking systems. Download the PDF and check it.</Banner>
      )}

      {hasPending && (
        <Banner
          tone="info"
          action={
            <button
              type="button"
              className="btn btn-ghost btn-sm"
              onClick={() => {
                setPins(new Set());
                setExcludes(new Set());
              }}
            >
              <RotateCcw size={14} strokeWidth={1.6} /> Reset
            </button>
          }
        >
          Changes pending ({pins.size} pinned, {excludes.size} left out). Press Regenerate to build a new version.
        </Banner>
      )}

      <div className="grid grid-cols-1 items-start gap-7 xl:grid-cols-[1.38fr_1fr]">
        <div className="rounded-2xl border border-line bg-paper-recessed px-5 pb-6 pt-4">
          <div className="mb-3.5 flex items-center justify-between gap-3 text-[12.5px] text-muted">
            <span>A4 preview · Black on white, ATS-safe</span>
            <span className="font-mono tabular-nums">210 × 297 mm</span>
          </div>
          <ResumePage s={s} />
        </div>

        <section className="xl:sticky xl:top-6" aria-label="Review">
          <div role="tablist" className="tabs">
            {(
              [
                ["bullets", "Bullets", bullets.length],
                ["coverage", "Coverage", undefined],
                ["gaps", "Gaps", gaps.length],
              ] as const
            ).map(([key, label, count]) => (
              <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)}>
                <span>{label}</span>
                {count !== undefined && (
                  <span className="rounded-full bg-paper-recessed px-1.5 py-0.5 text-xs tabular-nums text-muted">
                    {count}
                  </span>
                )}
              </button>
            ))}
          </div>

          <div role="tabpanel" className="space-y-3">
            {tab === "bullets" &&
              bullets.map((b) => (
                <BulletCard
                  key={b.id}
                  b={b}
                  pinned={pins.has(b.id)}
                  excluded={excludes.has(b.id)}
                  onPin={() => toggle(pins, setPins, b.id, excludes, setExcludes)}
                  onExclude={() => toggle(excludes, setExcludes, b.id, pins, setPins)}
                />
              ))}

            {tab === "coverage" && (
              <div className="card space-y-4">
                <div className="flex items-baseline justify-between gap-3">
                  <h3>Requirements covered</h3>
                  <span className="font-serif text-2xl font-semibold tabular-nums text-ink">{resume.coverage.toFixed(0)}%</span>
                </div>
                <div className="h-2.5 overflow-hidden rounded-full bg-teal-50" role="img" aria-label={`${resume.coverage.toFixed(0)} percent of requirement weight covered`}>
                  <i className="block h-full rounded-full bg-teal transition-all" style={{ width: `${Math.min(100, resume.coverage)}%` }} />
                </div>
                <p className="text-sm tabular-nums text-muted">
                  {covered} of {total} requirements matched, weighted by how much each requirement counts in the job
                  description.
                </p>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-xl border border-line bg-card-subtle px-4 py-3">
                    <div className="font-serif text-2xl font-semibold tabular-nums">{bullets.length}</div>
                    <div className="text-[13px] text-muted">Bullets selected</div>
                  </div>
                  <div className="rounded-xl border border-line bg-card-subtle px-4 py-3">
                    <div className="font-serif text-2xl font-semibold tabular-nums">{gaps.length}</div>
                    <div className="text-[13px] text-muted">Not covered yet</div>
                  </div>
                </div>
              </div>
            )}

            {tab === "gaps" &&
              (gaps.length === 0 ? (
                <div className="card space-y-2">
                  <span className="badge badge-ok">
                    <Check size={12} strokeWidth={2} /> Complete match
                  </span>
                  <p>Every requirement from this job description is covered by your record.</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {gaps.map((g) => (
                    <div key={g.requirement} className="card space-y-2">
                      <span className="badge badge-warn">Not covered yet</span>
                      <p className="text-[14.5px] leading-[22px]">This role asks for: {g.requirement}</p>
                      <p className="text-sm text-muted">Nothing in your record mentions it yet.</p>
                    </div>
                  ))}
                  <div className="pt-1.5">
                    <Link className="btn btn-secondary" to="/profile/facts">
                      <Plus size={16} strokeWidth={1.6} /> Add a fact if you have done this
                    </Link>
                  </div>
                </div>
              ))}
          </div>
        </section>
      </div>
    </>
  );
}
