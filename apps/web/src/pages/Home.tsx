import { ArrowRight, Briefcase, Check, ChevronRight, FilePlus2 } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Banner, Empty, PageHead, Skeleton } from "../components/ui";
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
      me,
      jobs,
      counts: { facts: facts.length, groups: groups.length, jobs: jobs.length },
      steps: [
        { label: "Header", detail: "Name, headline and contact details", to: "/profile", done: Boolean(me.name && me.email) },
        { label: "Education", detail: "Degrees and institutions", to: "/profile", done: education.length > 0 },
        { label: "Roles and projects", detail: "Where your work took place", to: "/profile", done: groups.length > 0 },
        { label: "Facts", detail: "Concrete outcomes and tools used", to: "/profile/facts", done: facts.length > 0 },
        { label: "Skills and extras", detail: "Skills, certificates or publications", to: "/profile", done: skills.length > 0 || items.length > 0 },
      ],
    };
  });

  const jobs = data?.jobs ?? [];
  const steps = data?.steps ?? [];
  const doneCount = steps.filter((s) => s.done).length;
  const greeting = data?.me.name ? `Welcome back, ${data.me.name.split(" ")[0]}` : "Home";

  return (
    <>
      <PageHead
        eyebrow="Overview"
        title={greeting}
        sub="Your record is the source of truth. Build a tailored single-page resume whenever a new role comes up."
        actions={
          <Link className="btn btn-primary" to="/jobs/new">
            <FilePlus2 size={18} strokeWidth={1.6} /> New job
          </Link>
        }
      />

      {error && <Banner tone="err">{error}</Banner>}

      <div className="space-y-6">
        <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[1.35fr_1fr]">
          <section className="card">
            <div className="mb-4 flex items-start justify-between gap-4">
              <div>
                <h3>Your record</h3>
                <p className="mt-0.5 text-sm text-muted">
                  {data ? `${doneCount} of ${steps.length} sections started` : "Loading your sections"}
                </p>
              </div>
              {data && (
                <span className={`badge tabular-nums ${doneCount === steps.length ? "badge-ok" : "badge-teal"}`}>
                  {doneCount}/{steps.length}
                </span>
              )}
            </div>

            {!data ? (
              <Skeleton rows={4} />
            ) : (
              <>
                <div className="my-3 mb-4 grid grid-cols-5 gap-1.5" aria-hidden="true">
                  {steps.map((s) => (
                    <span key={s.label} className={`h-1.5 rounded-full ${s.done ? "bg-teal" : "bg-paper-recessed"}`} />
                  ))}
                </div>

                <ul className="border-t border-line-subtle">
                  {steps.map((s) => (
                    <li key={s.label}>
                      <Link to={s.to} className="list-row group">
                        <div className="flex items-center gap-3">
                          <span
                            className={`grid size-6 shrink-0 place-items-center rounded-full ${
                              s.done ? "bg-teal-50 text-teal" : "border-[1.5px] border-line-strong"
                            }`}
                            aria-hidden="true"
                          >
                            {s.done && <Check size={14} strokeWidth={2.2} />}
                          </span>
                          <div>
                            <div className="text-[14.5px] font-medium">{s.label}</div>
                            <div className="text-xs text-muted">{s.detail}</div>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className={`badge ${s.done ? "badge-ok" : ""}`}>{s.done ? "Started" : "Not started"}</span>
                          <ChevronRight size={16} strokeWidth={1.6} className="text-muted transition group-hover:translate-x-0.5 group-hover:text-teal" />
                        </div>
                      </Link>
                    </li>
                  ))}
                </ul>

                <div className="card-footer">
                  <span className="text-sm text-muted">Update your record once; reuse it for every job.</span>
                  <Link to="/profile" className="btn btn-secondary btn-sm">
                    Open profile
                  </Link>
                </div>
              </>
            )}
          </section>

          <div className="space-y-6">
            <section className="space-y-2.5 rounded-[14px] border border-rail-line bg-rail p-6 text-white shadow-sm">
              <div className="text-[12.5px] font-medium tracking-[0.02em] text-[#c9a662]">Next step</div>
              <h2 className="text-white">Tailor for a new role</h2>
              <p className="text-sm text-rail-muted">
                Paste a job description to see what it asks for, select your strongest matching facts, and download an
                ATS-safe A4 PDF.
              </p>
              <div className="pt-1.5">
                <Link className="btn btn-on-dark" to="/jobs/new">
                  <FilePlus2 size={18} strokeWidth={1.6} /> Paste a job description
                </Link>
              </div>
            </section>

            {data && (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3" aria-label="Record summary">
                {[
                  [data.counts.facts, "Facts recorded"],
                  [data.counts.groups, "Roles & projects"],
                  [data.counts.jobs, "Jobs analyzed"],
                ].map(([val, label]) => (
                  <div key={String(label)} className="rounded-xl border border-line bg-card px-4 py-3.5 shadow-xs">
                    <div className="font-serif text-2xl font-semibold leading-7 tabular-nums text-ink">{val}</div>
                    <div className="mt-0.5 text-[13px] text-muted">{label}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <section className="card">
          <div className="mb-4 flex items-start justify-between gap-4">
            <div>
              <h3>Recent jobs</h3>
              <p className="mt-0.5 text-sm text-muted">Roles you have analyzed and tailored resumes for.</p>
            </div>
            {jobs.length > 0 && (
              <Link to="/jobs/new" className="btn btn-ghost btn-sm">
                Add another
              </Link>
            )}
          </div>

          {!data ? (
            <Skeleton rows={3} />
          ) : jobs.length > 0 ? (
            <ul className="border-t border-line-subtle">
              {jobs.slice(0, 6).map((j) => (
                <li key={j.id}>
                  <Link to={`/jobs/${j.id}`} className="list-row group">
                    <div className="min-w-0">
                      <div className="text-[15px] font-medium">{j.title || `${j.family} role`}</div>
                      <div className="mt-1 flex flex-wrap gap-1.5">
                        <span className="badge badge-teal">{j.family}</span>
                        <span className="badge">{j.seniority}</span>
                      </div>
                    </div>
                    <div className="flex shrink-0 items-center gap-2.5">
                      <span className="font-mono text-sm tabular-nums text-muted">
                        {new Date(j.created_at).toLocaleDateString()}
                      </span>
                      <ArrowRight size={17} strokeWidth={1.6} className="text-muted transition group-hover:translate-x-0.5 group-hover:text-teal" />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <Empty
              icon={<Briefcase size={24} strokeWidth={1.5} />}
              text="No jobs yet. Paste a job description to see what the role asks for."
              action={
                <Link className="btn btn-primary" to="/jobs/new">
                  <FilePlus2 size={18} strokeWidth={1.6} /> New job
                </Link>
              }
            />
          )}
        </section>
      </div>
    </>
  );
}
