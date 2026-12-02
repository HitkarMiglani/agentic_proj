import { Download, ShieldCheck, Trash2 } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { api, saveBlob, token } from "../api";
import { Modal } from "../components/feedback";
import { Field, PageHead } from "../components/ui";

export function Account() {
  const navigate = useNavigate();
  const [deleting, setDeleting] = useState(false);
  const [typed, setTyped] = useState("");

  const exportData = async () => {
    try {
      const data = await api.get<unknown>("/me/export");
      saveBlob(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }), "knapresume-export.json");
      toast.success("Export downloaded.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  const erase = async () => {
    try {
      await api.del("/me");
      token.clear();
      localStorage.clear();
      navigate("/sign-in");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  return (
    <>
      <PageHead
        eyebrow="Settings"
        title="Account"
        sub="Your record belongs to you. Export a complete copy or permanently remove everything."
      />

      <div className="max-w-[680px] space-y-6">
        <section className="card-subtle space-y-2">
          <div className="flex items-center gap-2.5">
            <ShieldCheck size={20} strokeWidth={1.6} className="text-teal" />
            <h3>Privacy guarantee</h3>
          </div>
          <p className="text-sm text-muted">
            No third-party scripts, analytics or external font hosts run on this page. Candidate text is never placed in
            URLs or application logs.
          </p>
        </section>

        <section className="card space-y-2.5">
          <h3>Export your data</h3>
          <p className="text-sm text-muted">
            Download everything stored on your account as a plain JSON file: profile, education, roles, facts, skills
            and jobs.
          </p>
          <div className="pt-1.5">
            <button className="btn btn-secondary" onClick={exportData}>
              <Download size={17} strokeWidth={1.6} /> Export JSON
            </button>
          </div>
        </section>

        <section className="mt-10 space-y-2.5 rounded-[14px] border border-err-line bg-card p-6 shadow-xs">
          <h3 className="text-err">Delete your account</h3>
          <p className="text-sm text-muted">
            This permanently removes your profile, education, roles and projects, facts, skills, jobs and every resume
            built from them. It cannot be undone.
          </p>
          <div className="pt-1.5">
            <button className="btn btn-danger-outline" onClick={() => setDeleting(true)}>
              <Trash2 size={17} strokeWidth={1.6} /> Delete account
            </button>
          </div>
        </section>
      </div>

      {deleting && (
        <Modal title="Delete your account?" onClose={() => setDeleting(false)}>
          <p className="text-sm">
            These will be removed for good: your profile, education, roles and projects, facts, skills, jobs and
            resumes.
          </p>
          <Field label="Type DELETE to confirm">
            {(p) => <input {...p} value={typed} placeholder="DELETE" onChange={(e) => setTyped(e.target.value)} />}
          </Field>
          <div className="flex items-center gap-3 pt-2">
            <button className="btn btn-danger" disabled={typed !== "DELETE"} onClick={erase}>
              Delete everything
            </button>
            <button className="btn btn-ghost" onClick={() => setDeleting(false)}>
              Cancel
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}
