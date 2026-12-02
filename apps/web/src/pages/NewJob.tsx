import { ArrowRight, Lock } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { api } from "../api";
import { Banner, Field, PageHead } from "../components/ui";
import type { Job } from "../types";

const NEXT_STEPS = [
  { title: "Extract requirements", desc: "Identifies what the role asks for and how each requirement is weighted." },
  { title: "Match your facts", desc: "Compares your stored record against the role without inventing anything." },
  { title: "Choose what fits", desc: "Selects the strongest combination of facts that fits a single A4 page." },
  { title: "Verify and export", desc: "Checks every number, tool and verb before rendering an ATS-safe PDF." },
];

export function NewJob() {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const navigate = useNavigate();
  const trimmedLen = text.trim().length;
  const tooShort = trimmedLen < 20;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const job = await api.post<Job>("/jobs", { raw_text: text.trim() });
      navigate(`/jobs/${job.id}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Something went wrong.";
      setError(`We couldn't read this job. Paste it as plain text and try again. (${message})`);
      toast.error("The job was not saved.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit}>
      <PageHead
        eyebrow="New application"
        title="New job"
        sub="Paste the job description as plain text to inspect its requirements and build a tailored resume."
        actions={
          <button className="btn btn-primary" type="submit" disabled={busy || tooShort}>
            {busy ? "Reading the job" : "Read the job"} <ArrowRight size={17} strokeWidth={1.6} />
          </button>
        }
      />

      {error && <Banner tone="err">{error}</Banner>}

      <div className="grid grid-cols-1 items-start gap-7 xl:grid-cols-[1.6fr_1fr]">
        <div className="card space-y-4">
          <Field
            label="Job description"
            help="Paste the full posting including responsibilities and qualifications. At least 20 characters."
          >
            {(p) => (
              <textarea
                {...p}
                value={text}
                maxLength={20000}
                placeholder="Paste the job posting text here..."
                onChange={(e) => setText(e.target.value)}
              />
            )}
          </Field>

          <div className="card-footer">
            <span className="font-mono text-xs tabular-nums text-muted">
              {trimmedLen.toLocaleString()} / 20,000 characters
            </span>
            <div className="flex items-center gap-2.5">
              <span className={`badge ${tooShort ? "" : "badge-ok"}`}>
                {tooShort ? "Need at least 20 characters" : "Ready to read"}
              </span>
              <button className="btn btn-primary btn-sm" type="submit" disabled={busy || tooShort}>
                {busy ? "Reading" : "Read the job"}
              </button>
            </div>
          </div>
        </div>

        <aside className="card-subtle space-y-4" aria-label="What happens next">
          <div>
            <h3>What happens next</h3>
            <p className="mt-1 text-sm text-muted">KnapResume runs a deterministic pipeline on your stored record.</p>
          </div>
          <ol className="space-y-3.5">
            {NEXT_STEPS.map((s, i) => (
              <li key={s.title} className="flex items-start gap-3">
                <span className="grid size-[22px] shrink-0 place-items-center rounded-full bg-teal-50 font-mono text-xs font-semibold text-teal" aria-hidden="true">
                  {i + 1}
                </span>
                <div>
                  <div className="text-sm font-medium">{s.title}</div>
                  <div className="mt-0.5 text-xs text-muted">{s.desc}</div>
                </div>
              </li>
            ))}
          </ol>
          <div className="flex items-start gap-2.5 border-t border-line pt-3 text-sm text-muted">
            <Lock size={15} strokeWidth={1.6} className="mt-0.5 shrink-0" />
            <span>Job text stays on your account and is never placed in URLs or logs.</span>
          </div>
        </aside>
      </div>
    </form>
  );
}
