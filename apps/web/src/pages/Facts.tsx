import { Plus, Sparkles } from "lucide-react";
import { useState, type FormEvent, type KeyboardEvent } from "react";
import { api } from "../api";
import { Modal, useToast } from "../components/feedback";
import { Banner, Empty, Field, PageHead, Skeleton } from "../components/ui";
import { useLoad } from "../hooks";
import type { Fact, FactIn, Group, Tag } from "../types";

const BLANK = { action_verb: "", what: "", how: "", metric_text: "" };

function TagReview({ fact, onClose }: { fact: Fact; onClose: () => void }) {
  const toast = useToast();
  const { data, error } = useLoad(() => api.get<Tag[]>(`/facts/${fact.id}/tags`));
  const [picked, setPicked] = useState<Set<number> | null>(null);
  const selected = picked ?? new Set((data ?? []).filter((t) => t.confirmed).map((t) => t.skill_id));
  const flip = (id: number) => {
    const next = new Set(selected);
    if (!next.delete(id)) next.add(id);
    setPicked(next);
  };
  const confirm = async () => {
    try {
      await api.post(`/facts/${fact.id}/tags/confirm`, { skill_ids: [...selected] });
      toast("ok", "Skills confirmed.");
      onClose();
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };
  return (
    <Modal title="Skills found in this fact" onClose={onClose}>
      {error && <Banner tone="err">{error}</Banner>}
      {!data && !error && <Skeleton />}
      {data?.length === 0 && <p className="muted">No skills were found in this fact.</p>}
      {data?.map((t) => (
        <label key={t.skill_id} className="row" style={{ minHeight: 40 }}>
          <input type="checkbox" style={{ width: 20, minHeight: 20 }} checked={selected.has(t.skill_id)} onChange={() => flip(t.skill_id)} />
          {t.name}
        </label>
      ))}
      <div className="row" style={{ marginTop: 24 }}>
        <button className="btn btn-primary" onClick={confirm} disabled={!data}>
          Confirm
        </button>
        <button className="btn btn-ghost" onClick={onClose}>
          Cancel
        </button>
      </div>
    </Modal>
  );
}

function FactForm({ groups, initial, onSaved, onCancel }: { groups: Group[]; initial?: Fact; onSaved: () => void; onCancel: () => void }) {
  const toast = useToast();
  const [groupId, setGroupId] = useState(initial?.group_id ?? groups[0]?.id ?? 0);
  const [v, setV] = useState(initial ? { action_verb: initial.action_verb, what: initial.what, how: initial.how, metric_text: initial.metric_text } : BLANK);
  const [tools, setTools] = useState<string[]>(initial?.tools ?? []);
  const [toolDraft, setToolDraft] = useState("");
  const [busy, setBusy] = useState(false);

  const addTool = () => {
    const t = toolDraft.trim();
    if (t && !tools.includes(t) && tools.length < 15) setTools([...tools, t]);
    setToolDraft("");
  };
  const onToolKey = (e: KeyboardEvent) => {
    if (e.key === "Enter") {
      e.preventDefault();
      addTool();
    }
  };
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const body: FactIn = { group_id: groupId, ...v, tools };
      if (initial) await api.patch(`/facts/${initial.id}`, { ...v, tools });
      else await api.post("/facts", body);
      toast("ok", "Fact saved.");
      onSaved();
    } catch (err) {
      toast("err", err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };
  return (
    <form className="card form-col" onSubmit={submit}>
      {!initial && (
        <Field label="Role or project">
          {(p) => (
            <select {...p} value={groupId} onChange={(e) => setGroupId(Number(e.target.value))}>
              {groups.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.title}
                </option>
              ))}
            </select>
          )}
        </Field>
      )}
      <Field label="Action verb" help="For example: Built, Led, Reduced.">
        {(p) => <input {...p} required maxLength={40} value={v.action_verb} onChange={(e) => setV({ ...v, action_verb: e.target.value })} />}
      </Field>
      <Field label="What you did">
        {(p) => <input {...p} required maxLength={300} value={v.what} onChange={(e) => setV({ ...v, what: e.target.value })} />}
      </Field>
      <Field label="How" help="Optional.">
        {(p) => <input {...p} maxLength={300} value={v.how} onChange={(e) => setV({ ...v, how: e.target.value })} />}
      </Field>
      <Field label="Result or figure" help="Optional. Use the exact numbers; they are checked against this text.">
        {(p) => <input {...p} maxLength={200} value={v.metric_text} onChange={(e) => setV({ ...v, metric_text: e.target.value })} />}
      </Field>
      <Field label="Tools" help="Press Enter to add each one.">
        {(p) => (
          <>
            <input {...p} value={toolDraft} onChange={(e) => setToolDraft(e.target.value)} onKeyDown={onToolKey} onBlur={addTool} />
            <ul className="chips" style={{ listStyle: "none", padding: 0, margin: "8px 0 0" }}>
              {tools.map((t) => (
                <li key={t} className="chip">
                  {t}
                  <button type="button" aria-label={`Remove ${t}`} onClick={() => setTools(tools.filter((x) => x !== t))}>
                    ×
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}
      </Field>
      <div className="row" style={{ marginTop: 24 }}>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          Save
        </button>
        <button className="btn btn-ghost" type="button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  );
}

export function Facts() {
  const toast = useToast();
  const { data, error, reload } = useLoad(async () => {
    const [facts, groups] = await Promise.all([api.get<Fact[]>("/facts"), api.get<Group[]>("/groups")]);
    return { facts, groups };
  });
  const [editing, setEditing] = useState<Fact | "new" | null>(null);
  const [reviewing, setReviewing] = useState<Fact | null>(null);
  const [removing, setRemoving] = useState<Fact | null>(null);

  const remove = async (fact: Fact) => {
    try {
      await api.del(`/facts/${fact.id}`);
      setRemoving(null);
      await reload();
      toast("ok", "Fact removed.");
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  const noGroups = data && data.groups.length === 0;
  return (
    <>
      <PageHead
        title="Facts"
        sub="Record what you did. Each fact is one thing you can say about your work."
        actions={
          <button className="btn btn-primary" onClick={() => setEditing("new")} disabled={!data || Boolean(noGroups)}>
            <Plus size={20} strokeWidth={1.5} /> Add a fact
          </button>
        }
      />
      {error && <Banner tone="err">{error}</Banner>}
      {noGroups && <Banner tone="warn">Add a role or project in Profile first, then record facts under it.</Banner>}
      {editing && data && (
        <div style={{ marginBottom: 24 }}>
          <FactForm
            groups={data.groups}
            initial={editing === "new" ? undefined : editing}
            onCancel={() => setEditing(null)}
            onSaved={() => {
              setEditing(null);
              void reload();
            }}
          />
        </div>
      )}
      {!data ? (
        <Skeleton rows={4} />
      ) : data.facts.length === 0 ? (
        <Empty icon={<Sparkles size={32} strokeWidth={1.5} />} text="No facts yet. Add what you did." />
      ) : (
        <div className="stack-sm">
          {data.facts.map((f) => (
            <article key={f.id} className="card stack-sm">
              <div className="row between">
                <span className="muted small">{data.groups.find((g) => g.id === f.group_id)?.title}</span>
                {f.indexed && <span className="badge badge-indexed">Indexed</span>}
              </div>
              <p>{f.canonical_text}</p>
              {f.tools.length > 0 && (
                <ul className="chips" style={{ listStyle: "none", padding: 0, margin: 0 }}>
                  {f.tools.map((t) => (
                    <li key={t} className="chip" style={{ paddingRight: 8 }}>
                      {t}
                    </li>
                  ))}
                </ul>
              )}
              <div className="row">
                <button className="btn btn-ghost" onClick={() => setEditing(f)}>
                  Edit
                </button>
                <button className="btn btn-ghost" onClick={() => setReviewing(f)}>
                  Review skills
                </button>
                <button className="btn btn-ghost" onClick={() => setRemoving(f)}>
                  Remove
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
      {reviewing && <TagReview fact={reviewing} onClose={() => setReviewing(null)} />}
      {removing && (
        <Modal title="Remove this fact?" onClose={() => setRemoving(null)}>
          <p>{removing.canonical_text}</p>
          <p className="muted small">It will no longer be used in new resumes. Existing resumes are not changed.</p>
          <div className="row" style={{ marginTop: 24 }}>
            <button className="btn btn-danger" onClick={() => remove(removing)}>
              Remove
            </button>
            <button className="btn btn-ghost" onClick={() => setRemoving(null)}>
              Keep
            </button>
          </div>
        </Modal>
      )}
    </>
  );
}
