import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { useToast } from "../components/feedback";
import { Banner, Field, PageHead } from "../components/ui";
import type { Job } from "../types";

export function NewJob() {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const navigate = useNavigate();
  const toast = useToast();
  const tooShort = text.trim().length < 20;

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
      toast("err", "The job was not saved.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form onSubmit={submit}>
      <PageHead
        title="New job"
        sub="Paste the job description as plain text."
        actions={
          <button className="btn btn-primary" type="submit" disabled={busy || tooShort}>
            {busy ? "Reading the job" : "Read the job"}
          </button>
        }
      />
      {error && <Banner tone="err">{error}</Banner>}
      <div className="form-col">
        <Field label="Job description" help="At least 20 characters. The text stays on your account and is not put in any link.">
          {(p) => <textarea {...p} value={text} maxLength={20000} onChange={(e) => setText(e.target.value)} />}
        </Field>
      </div>
    </form>
  );
}
