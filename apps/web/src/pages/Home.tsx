import { ArrowRight, Check, Circle } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { PageHead, Skeleton, Banner } from "../components/ui";
import { useLoad } from "../hooks";
import type { Candidate, Education, Fact, Group, JobSummary, SectionItem, Skill } from "../types";


export function Home() {
  const { data, error } = useLoad(async () => {
    const [me, education, groups, facts, items, skills, jobs] = await Promise.all([
      api.get<Candidate>("/me"),
      api.get<Education[]>("/education"),
      api.get<Group[]>("/groups"),
      api.get<Fact[]>("/facts"),
      api.get<SectionItem[]>("/section-items"),
      api.get<Skill[]>("/skills"),
      api.get<JobSummary[]>("/jobs"),
    ]);
    return {
      jobs,
      steps: [
        { label: "Header", to: "/profile", done: Boolean(me.name && me.email) },
        { label: "Education", to: "/profile", done: education.length > 0 },
        { label: "Roles and projects", to: "/profile", done: groups.length > 0 },
        { label: "Facts", to: "/profile/facts", done: facts.length > 0 },
        { label: "Skills and extras", to: "/profile", done: skills.length > 0 || items.length > 0 },
      ],
    };
  });
  const jobs = data?.jobs ?? [];
  const steps = data?.steps ?? [];

  return (
    <>
      <PageHead
        title="Home"
        sub="Where you are."
        actions={
          <Link className="btn btn-primary" to="/jobs/new">
            New job
          </Link>
        }
      />
      {error && <Banner tone="err">{error}</Banner>}
      <div className="stack">
        <section className="card stack-sm">
          <h3>Your record</h3>
          {!data ? (
            <Skeleton />
          ) : (
            <>
              <p>
                {steps.filter((s) => s.done).length} of {steps.length} sections started
              </p>
              <ul style={{ listStyle: "none", padding: 0, margin: 0 }} className="stack-sm">
                {steps.map((s) => (
                  <li key={s.label}>
                    <Link to={s.to} className="row">
                      {s.done ? <Check size={20} strokeWidth={1.5} /> : <Circle size={20} strokeWidth={1.5} />}
                      <span>{s.label}</span>
                      <span className="muted small">{s.done ? "Started" : "Not started"}</span>
                    </Link>
                  </li>
                ))}
              </ul>
              <Link to="/profile" className="btn btn-secondary" style={{ marginTop: 16 }}>
                Open profile
              </Link>
            </>
          )}
        </section>
        <section className="card stack-sm">
          <h3>Recent jobs</h3>
          {!data ? (
            <Skeleton rows={2} />
          ) : jobs.length > 0 ? (
            <ul style={{ listStyle: "none", padding: 0, margin: 0 }} className="stack-sm">
              {jobs.slice(0, 5).map((j) => (
                <li key={j.id}>
                  <Link to={`/jobs/${j.id}`} className="row between">
                    <span>{j.title || `${j.family} role`}</span>
                    <span className="muted small row">
                      {new Date(j.created_at).toLocaleDateString()} <ArrowRight size={20} strokeWidth={1.5} />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted">No job yet. Paste a job description to begin.</p>
          )}
        </section>
      </div>
    </>
  );
}
