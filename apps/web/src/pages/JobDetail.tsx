import { ArrowRight, FileText } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { api } from "../api";
import { Banner, PageHead, Skeleton } from "../components/ui";
import { useLoad } from "../hooks";
import type { Job, Resume, ResumeSummary } from "../types";

const STEPS = [
  "Reading the job",
  "Matching your facts",
  "Choosing what fits",
  "Rewording",
  "Checking",
  "Building the page",
];

function importanceTone(value: string): string {
  const norm = value.toLowerCase();
  if (norm.includes("must") || norm.includes("required") || norm.includes("high")) return "badge-teal";
  if (norm.includes("nice") || norm.includes("preferred") || norm.includes("low")) return "";
  return "badge-indexed";
}

export function JobDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { data: job, error } = useLoad(() => api.get<Job>(`/jobs/${id}`));
  const { data: versions } = useLoad(() => api.get<ResumeSummary[]>(`/jobs/${id}/resumes`));
  const [busy, setBusy] = useState(false);
  const [buildError, setBuildError] = useState<string>();

  const build = async () => {
    setBusy(true);
    setBuildError(undefined);
    try {
      const resume = await api.post<Resume>(`/jobs/${id}/resumes`, { pins: [], excludes: [] });
      navigate(`/resumes/${resume.id}`);
    } catch (e) {
      setBuildError(e instanceof Error ? e.message : "Something went wrong.");
      setBusy(false);
    }
  };

  const requirements = job?.parsed.requirements ?? [];
  const maxWeight = Math.max(0.0001, ...requirements.map((r) => r.weight ?? 0));

  return (
    <>
      <PageHead
        eyebrow="Requirements"
        title={job?.parsed.title || "Requirements"}
        sub="This is what the job asks for, weighted by importance. Build a resume to see how your record matches it."
        actions={
          <button className="btn btn-primary" onClick={build} disabled={!job || busy}>
            <FileText size={18} strokeWidth={1.6} /> {busy ? "Building your resume" : "Build resume"}
          </button>
        }
      />

      {job && (
        <div className="mb-6 flex flex-wrap gap-2">
          <span className="badge badge-teal">{job.family}</span>
          <span className="badge">{job.seniority}</span>
          <span className="badge tabular-nums">{requirements.length} requirements</span>
        </div>
      )}

      {(error || buildError) && <Banner tone="err">{error ?? buildError}</Banner>}

      {busy && (
        <section className="card mb-6 space-y-4" role="status">
          <div>
            <h3>Building your resume</h3>
            <p className="mt-0.5 text-sm text-muted">
              Running deterministic selection, verification checks V1–V4, and A4 PDF rendering.
            </p>
          </div>
          <ol className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {STEPS.map((s, i) => (
              <li key={s} className="flex items-center gap-2 rounded-lg border border-line-subtle bg-card-subtle px-3 py-2.5 text-[13.5px]">
                <span className="grid size-[22px] shrink-0 place-items-center rounded-full bg-teal-50 font-mono text-xs font-semibold text-teal" aria-hidden="true">
                  {i + 1}
                </span>
                <span>{s}</span>
              </li>
            ))}
          </ol>
        </section>
      )}

      <div className="space-y-6">
        {versions && versions.length > 0 && (
          <section className="card">
            <div className="mb-4">
              <h3>Resumes built for this job</h3>
              <p className="mt-0.5 text-sm text-muted">
                Open any version to inspect its bullets, pin facts, or download the PDF.
              </p>
            </div>
            <ul className="border-t border-line-subtle">
              {versions.map((r) => (
                <li key={r.id}>
                  <Link to={`/resumes/${r.id}`} className="list-row group">
                    <div className="flex flex-wrap items-center gap-3">
                      <span className="badge badge-indexed tabular-nums">Version {r.version}</span>
                      <div className="flex items-center gap-2">
                        <span className="inline-block h-[7px] w-[84px] overflow-hidden rounded-full bg-teal-50" aria-hidden="true">
                          <i className="block h-full rounded-full bg-teal" style={{ width: `${Math.min(100, r.coverage)}%` }} />
                        </span>
                        <span className="text-sm tabular-nums">{r.coverage.toFixed(0)}% of requirement weight covered</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-muted">Open workspace</span>
                      <ArrowRight size={16} strokeWidth={1.6} className="text-muted transition group-hover:translate-x-0.5 group-hover:text-teal" />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </section>
        )}

        <section className="card overflow-hidden p-0">
          <div className="border-b border-line-subtle px-6 py-4">
            <h3>Parsed requirements</h3>
            <p className="mt-0.5 text-sm tabular-nums text-muted">
              {requirements.length} requirements extracted from the posting, ordered with their relative weights.
            </p>
          </div>
          {!job ? (
            <div className="p-6">
              <Skeleton rows={5} />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-sm tabular-nums">
                <thead>
                  <tr className="border-b border-line bg-card-subtle text-left text-[13px] font-semibold text-muted">
                    <th className="px-4 py-3">Requirement</th>
                    <th className="px-4 py-3">Importance</th>
                    <th className="px-4 py-3 text-right">Weight</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {requirements.map((r) => (
                    <tr key={r.text} className="transition-colors hover:bg-card-subtle">
                      <td className="px-4 py-3">{r.text}</td>
                      <td className="px-4 py-3">
                        <span className={`badge ${importanceTone(r.importance)}`}>{r.importance.replace(/_/g, " ")}</span>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-right font-mono">
                        <span className="mr-2.5 inline-block h-[7px] w-[72px] overflow-hidden rounded-full bg-teal-50 align-middle" aria-hidden="true">
                          <i className="block h-full rounded-full bg-teal" style={{ width: `${((r.weight ?? 0) / maxWeight) * 100}%` }} />
                        </span>
                        {(r.weight ?? 0).toFixed(2)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
