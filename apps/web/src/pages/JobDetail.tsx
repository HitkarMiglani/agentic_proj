import { useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { api } from "../api";
import { Banner, PageHead, Skeleton } from "../components/ui";
import { useLoad } from "../hooks";
import type { Job, Resume, ResumeSummary } from "../types";

const STEPS = ["Reading the job", "Matching your facts", "Choosing what fits", "Rewording", "Checking", "Building the page"];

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
        title={job?.parsed.title || "Requirements"}
        sub={job ? `${job.family} · ${job.seniority}. This is what the job asks for.` : undefined}
        actions={
          <button className="btn btn-primary" onClick={build} disabled={!job || busy}>
            {busy ? "Building your resume" : "Build resume"}
          </button>
        }
      />
      {(error || buildError) && <Banner tone="err">{error ?? buildError}</Banner>}
      {busy && (
        <div className="card stack-sm" style={{ marginBottom: 24 }} role="status">
          <h3>Working through these steps</h3>
          <ol className="progress">
            {STEPS.map((s) => (
              <li key={s}>{s}</li>
            ))}
          </ol>
        </div>
      )}
      {versions && versions.length > 0 && (
        <div className="card stack-sm" style={{ marginBottom: 24 }}>
          <h3>Resumes for this job</h3>
          <ul style={{ listStyle: "none", padding: 0, margin: 0 }} className="stack-sm">
            {versions.map((r) => (
              <li key={r.id}>
                <Link to={`/resumes/${r.id}`}>
                  Version {r.version} · {r.coverage.toFixed(0)}% of requirement weight covered
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      <div className="card">
        {!job ? (
          <Skeleton rows={5} />
        ) : (
          <table>
            <caption className="small muted" style={{ textAlign: "left", paddingBottom: 8 }}>
              {requirements.length} requirements, with how much each counts
            </caption>
            <thead>
              <tr>
                <th>Requirement</th>
                <th>Importance</th>
                <th className="num">Weight</th>
              </tr>
            </thead>
            <tbody>
              {requirements.map((r) => (
                <tr key={r.text}>
                  <td>{r.text}</td>
                  <td>{r.importance}</td>
                  <td className="num">
                    <span className="bar" aria-hidden="true">
                      <i style={{ width: `${((r.weight ?? 0) / maxWeight) * 100}%` }} />
                    </span>
                    {(r.weight ?? 0).toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
