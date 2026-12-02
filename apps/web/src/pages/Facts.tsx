import { Check, ListChecks, Pencil, Plus, Tag as TagIcon, Trash2 } from "lucide-react";
import { useState, type FormEvent, type KeyboardEvent } from "react";
import { toast } from "sonner";
import { api } from "../api";
import { Modal } from "../components/feedback";
import { Banner, Empty, Field, PageHead, Skeleton } from "../components/ui";
import { useLoad } from "../hooks";
import type { Fact, FactIn, Group, Tag } from "../types";

const BLANK = { action_verb: "", what: "", how: "", metric_text: "" };

function TagReview({ fact, onClose }: { fact: Fact; onClose: () => void }) {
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
      toast.success("Skills confirmed.");
      onClose();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };
  return (
    <Modal title="Skills found in this fact" onClose={onClose}>
      {error && <Banner tone="err">{error}</Banner>}
      {!data && !error && <Skeleton />}
      {data?.length === 0 && <p className="text-muted">No skills were found in this fact.</p>}
      <div className="space-y-1">
        {data?.map((t) => (
          <label key={t.skill_id} className="flex min-h-10 cursor-pointer items-center gap-3">
            <input type="checkbox" className="size-[18px] accent-teal" checked={selected.has(t.skill_id)} onChange={() => flip(t.skill_id)} />
            <span>{t.name}</span>
          </label>
        ))}
      </div>
      <div className="flex items-center gap-3 pt-2">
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
      toast.success("Fact saved.");
      onSaved();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card max-w-[680px] space-y-4" onSubmit={submit}>
      <h3>{initial ? "Edit fact" : "Add a fact"}</h3>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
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
      </div>

      <Field label="What you did">
        {(p) => <input {...p} required maxLength={300} value={v.what} onChange={(e) => setV({ ...v, what: e.target.value })} />}
      </Field>
      <Field label="How" help="Optional. Method, architecture, or scope.">
        {(p) => <input {...p} maxLength={300} value={v.how} onChange={(e) => setV({ ...v, how: e.target.value })} />}
      </Field>
      <Field label="Result or figure" help="Optional. Use exact numbers; rewrites are checked against this text.">
        {(p) => <input {...p} maxLength={200} value={v.metric_text} onChange={(e) => setV({ ...v, metric_text: e.target.value })} />}
      </Field>
      <Field label="Tools" help="Press Enter to add each one.">
        {(p) => (
          <>
            <input {...p} value={toolDraft} placeholder="e.g. Python, Kafka, Redis" onChange={(e) => setToolDraft(e.target.value)} onKeyDown={onToolKey} onBlur={addTool} />
            {tools.length > 0 && (
              <ul className="mt-2 flex flex-wrap gap-1.5">
                {tools.map((t) => (
                  <li key={t} className="chip pr-1">
                    <span>{t}</span>
                    <button
                      type="button"
                      aria-label={`Remove ${t}`}
                      onClick={() => setTools(tools.filter((x) => x !== t))}
                      className="inline-flex size-[22px] cursor-pointer items-center justify-center rounded text-muted hover:bg-paper-recessed hover:text-ink"
                    >
                      ×
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </Field>

      <div className="card-footer">
        <div className="flex items-center gap-3">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? "Saving" : "Save fact"}
          </button>
          <button className="btn btn-ghost" type="button" onClick={onCancel}>
            Cancel
          </button>
        </div>
      </div>
    </form>
  );
}

export function Facts() {
  const { data, error, reload } = useLoad(async () => {
    const [facts, groups] = await Promise.all([api.get<Fact[]>("/facts"), api.get<Group[]>("/groups")]);
    return { facts, groups };
  });
  const [editing, setEditing] = useState<Fact | "new" | null>(null);
  const [reviewing, setReviewing] = useState<Fact | null>(null);
  const [removing, setRemoving] = useState<Fact | null>(null);
  const [filterGroup, setFilterGroup] = useState<number | "all">("all");

  const remove = async (fact: Fact) => {
    try {
      await api.del(`/facts/${fact.id}`);
      setRemoving(null);
      await reload();
      toast.success("Fact removed.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  const noGroups = data && data.groups.length === 0;
  const indexedCount = data ? data.facts.filter((f) => f.indexed).length : 0;
  const visibleFacts = data ? (filterGroup === "all" ? data.facts : data.facts.filter((f) => f.group_id === filterGroup)) : [];

  return (
    <>
      <PageHead
        eyebrow="Your record"
        title="Facts"
        sub="Record what you did. Each fact is one verified unit of work that can be selected for a resume."
        actions={
          <button className="btn btn-primary" onClick={() => setEditing("new")} disabled={!data || Boolean(noGroups)}>
            <Plus size={18} strokeWidth={1.6} /> Add a fact
          </button>
        }
      />

      {error && <Banner tone="err">{error}</Banner>}
      {noGroups && <Banner tone="warn">Add a role or project in Profile first, then record facts under it.</Banner>}

      {editing && data && (
        <div className="mb-6">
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
        <Empty
          icon={<ListChecks size={24} strokeWidth={1.5} />}
          text="No facts yet. Add what you did so KnapResume can match your record to job descriptions."
          action={
            !noGroups ? (
              <button className="btn btn-primary" onClick={() => setEditing("new")}>
                <Plus size={18} strokeWidth={1.6} /> Add your first fact
              </button>
            ) : undefined
          }
        />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3" aria-label="Facts summary">
            {[
              [data.facts.length, "Total facts"],
              [indexedCount, "Indexed and ready"],
              [data.groups.length, "Roles & projects"],
            ].map(([val, label]) => (
              <div key={String(label)} className="rounded-xl border border-line bg-card px-4 py-3.5 shadow-xs">
                <div className="font-serif text-2xl font-semibold leading-7 tabular-nums text-ink">{val}</div>
                <div className="mt-0.5 text-[13px] text-muted">{label}</div>
              </div>
            ))}
          </div>

          {data.groups.length > 1 && (
            <div className="flex flex-wrap items-center gap-2" role="group" aria-label="Filter by role or project">
              <button
                type="button"
                aria-pressed={filterGroup === "all"}
                onClick={() => setFilterGroup("all")}
                className="h-8 cursor-pointer rounded-full border border-line bg-card px-3 text-[13px] font-medium text-muted transition hover:border-line-strong hover:text-ink aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white"
              >
                All ({data.facts.length})
              </button>
              {data.groups.map((g) => (
                <button
                  key={g.id}
                  type="button"
                  aria-pressed={filterGroup === g.id}
                  onClick={() => setFilterGroup(g.id)}
                  className="h-8 cursor-pointer rounded-full border border-line bg-card px-3 text-[13px] font-medium text-muted transition hover:border-line-strong hover:text-ink aria-pressed:border-ink aria-pressed:bg-ink aria-pressed:text-white"
                >
                  {g.title} ({data.facts.filter((f) => f.group_id === g.id).length})
                </button>
              ))}
            </div>
          )}

          <div className="space-y-4">
            {visibleFacts.map((f) => {
              const group = data.groups.find((g) => g.id === f.group_id);
              return (
                <article key={f.id} className="card space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="badge badge-teal">{group?.title ?? "Unassigned"}</span>
                      {group?.org && <span className="text-xs text-muted">{group.org}</span>}
                    </div>
                    {f.indexed && (
                      <span className="badge badge-indexed">
                        <Check size={12} strokeWidth={2} /> Indexed
                      </span>
                    )}
                  </div>

                  <p className="text-[15.5px] leading-6">{f.canonical_text}</p>

                  {f.tools.length > 0 && (
                    <ul className="flex flex-wrap gap-1.5">
                      {f.tools.map((t) => (
                        <li key={t} className="chip">
                          {t}
                        </li>
                      ))}
                    </ul>
                  )}

                  <div className="card-footer">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <button className="btn btn-ghost btn-sm" onClick={() => setEditing(f)}>
                        <Pencil size={15} strokeWidth={1.6} /> Edit
                      </button>
                      <button className="btn btn-ghost btn-sm" onClick={() => setReviewing(f)}>
                        <TagIcon size={15} strokeWidth={1.6} /> Review skills
                      </button>
                    </div>
                    <button className="btn btn-ghost btn-sm" onClick={() => setRemoving(f)}>
                      <Trash2 size={15} strokeWidth={1.6} /> Remove
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        </div>
      )}

      {reviewing && <TagReview fact={reviewing} onClose={() => setReviewing(null)} />}
      {removing && (
        <Modal title="Remove this fact?" onClose={() => setRemoving(null)}>
          <p>{removing.canonical_text}</p>
          <p className="text-sm text-muted">It will no longer be used in new resumes. Existing resumes are not changed.</p>
          <div className="flex items-center gap-3 pt-2">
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
