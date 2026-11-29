import { Download } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, saveBlob, token } from "../api";
import { Modal, useToast } from "../components/feedback";
import { Field, PageHead } from "../components/ui";

export function Account() {
  const toast = useToast();
  const navigate = useNavigate();
  const [deleting, setDeleting] = useState(false);
  const [typed, setTyped] = useState("");

  const exportData = async () => {
    try {
      const data = await api.get<unknown>("/me/export");
      saveBlob(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }), "knapresume-export.json");
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  const erase = async () => {
    try {
      await api.del("/me");
      token.clear();
      localStorage.clear();
      navigate("/sign-in");
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  return (
    <>
      <PageHead title="Account" sub="Export or delete your data." />
      <div className="stack form-col">
        <section className="card stack-sm">
          <h3>Export your data</h3>
          <p className="muted">Download everything we store as a JSON file: profile, facts, skills and jobs.</p>
          <button className="btn btn-secondary" onClick={exportData}>
            <Download size={20} strokeWidth={1.5} /> Export
          </button>
        </section>
        <div style={{ height: 48 }} />
        <section className="card stack-sm">
          <h3>Delete your account</h3>
          <p className="muted">This removes your profile, facts, skills, jobs and every resume built from them. It cannot be undone.</p>
          <button className="btn btn-secondary" onClick={() => setDeleting(true)}>
            Delete account
          </button>
        </section>
      </div>
      {deleting && (
        <Modal title="Delete your account?" onClose={() => setDeleting(false)}>
          <p>These will be removed for good: your profile, education, roles and projects, facts, skills, jobs and resumes.</p>
          <Field label="Type DELETE to confirm">{(p) => <input {...p} value={typed} onChange={(e) => setTyped(e.target.value)} />}</Field>
          <div className="row" style={{ marginTop: 24 }}>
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
