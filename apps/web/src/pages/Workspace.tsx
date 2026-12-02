import { Check, Download, Pin, PinOff, RefreshCw, Ban, TriangleAlert } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, saveBlob } from "../api";
import { useToast } from "../components/feedback";
import { Banner, PageHead, Skeleton } from "../components/ui";
import type { Bullet, Resume, Snapshot } from "../types";

type Tab = "bullets" | "coverage" | "gaps";
const CHECKS: Record<string, string> = {
  V1: "Numbers match your record",
  V2: "No new tools or skills",
  V3: "Same action",
  V4: "Fits its lines",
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
    <article className="page" aria-label="Resume preview, text version">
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
              {e.institution}, <span className="plain">{e.degree}</span>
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
                    <span className="period">{g.period}</span>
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
  return (
    <div className="bullet-card stack-sm">
      <p>{b.text}</p>
      <div className="chips">
        {Object.entries(b.validators).map(([k, ok]) => (
          <span key={k} className={`badge ${ok ? "badge-ok" : "badge-warn"}`} title={CHECKS[k]}>
            {ok ? <Check size={12} /> : <TriangleAlert size={12} />} {CHECKS[k]}
          </span>
        ))}
      </div>
      <button className="btn btn-ghost" onClick={() => setOpen(!open)} aria-expanded={open}>
        {open ? "Hide why" : "Why this line"}
      </button>
      {open && (
        <div className="stack-sm small">
          <p className="muted">{b.source === "original" ? "Your wording, unchanged." : "Reworded from your record:"}</p>
          <p className="original">{b.original}</p>
          <p>
            {b.covers.length
              ? `Covers: ${b.covers.map((c) => c.requirement).join("; ")}`
              : `Closest requirement: ${b.closest_requirement?.requirement ?? "none"}`}
          </p>
        </div>
      )}
      <div className="row">
        <button className="btn btn-ghost" onClick={onPin} aria-pressed={pinned}>
          {pinned ? <PinOff size={20} strokeWidth={1.5} /> : <Pin size={20} strokeWidth={1.5} />}
          {pinned ? "Unpin" : "Keep this fact"}
        </button>
        <button className="btn btn-ghost" onClick={onExclude} aria-pressed={excluded}>
          <Ban size={20} strokeWidth={1.5} /> {excluded ? "Allow again" : "Leave out"}
        </button>
      </div>
    </div>
  );
}

export function Workspace() {
  const { id } = useParams();
  const toast = useToast();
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
      toast("ok", "A new version is ready.");
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  const download = async () => {
    if (!resume) return;
    try {
      saveBlob(await api.blob(`/resumes/${resume.id}/pdf`), `resume-${resume.id}.pdf`);
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  if (error) return <Banner tone="err">{error}</Banner>;
  if (!resume) return <Skeleton rows={6} />;
  const s = resume.snapshot;
  const total = s.requirements.length;
  const covered = Math.round((resume.coverage / 100) * total);
  const bullets = s.groups.flatMap((g) => g.bullets);

  return (
    <>
      <PageHead
        title="Your resume"
        sub="Nothing here is invented. Every line comes from your record."
        actions={
          <>
            <button className="btn btn-secondary" onClick={regenerate} disabled={busy}>
              <RefreshCw size={20} strokeWidth={1.5} /> {busy ? "Rebuilding" : "Regenerate"}
            </button>
            <button className="btn btn-primary" onClick={download}>
              <Download size={20} strokeWidth={1.5} /> Download PDF
            </button>
          </>
        }
      />
      {!s.ats_text_recoverable && (
        <Banner tone="warn">Some text may not be readable by applicant tracking systems. Download the PDF and check it.</Banner>
      )}
      <div className="workspace">
        <ResumePage s={s} />
        <section aria-label="Review">
          <div role="tablist" className="tabs">
            {(["bullets", "coverage", "gaps"] as Tab[]).map((t) => (
              <button key={t} role="tab" aria-selected={tab === t} onClick={() => setTab(t)}>
                {t[0]!.toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>
          <div role="tabpanel">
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
              <div className="card stack-sm">
                <p>
                  Requirements covered: {covered} of {total}
                </p>
                <div className="coverage-bar" role="img" aria-label={`${resume.coverage.toFixed(0)} percent of requirement weight covered`}>
                  <i style={{ width: `${Math.min(100, resume.coverage)}%` }} />
                </div>
                <p className="muted small">Weighted by how much each requirement counts: {resume.coverage.toFixed(0)}%.</p>
              </div>
            )}
            {tab === "gaps" &&
              (s.coverage.gaps.length === 0 ? (
                <p className="muted">Every requirement is covered by your record.</p>
              ) : (
                <div className="stack-sm">
                  {s.coverage.gaps.map((g) => (
                    <div key={g.requirement} className="card stack-sm">
                      <span className="badge badge-warn">Not covered yet</span>
                      <p>This role asks for: {g.requirement}</p>
                      <p className="muted small">Nothing in your record matches it yet.</p>
                    </div>
                  ))}
                  <Link className="btn btn-secondary" to="/profile/facts">
                    Add a fact if you have done this
                  </Link>
                </div>
              ))}
          </div>
        </section>
      </div>
    </>
  );
}
