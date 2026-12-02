import { Award, Briefcase, GraduationCap, Pencil, Plus, Trash2, Wrench, X } from "lucide-react";
import { useState, type FormEvent, type ReactNode } from "react";
import { toast } from "sonner";
import { api } from "../api";
import { Banner, Empty, Field, PageHead, Skeleton } from "../components/ui";
import { useLoad } from "../hooks";
import type { Candidate, Education, Group, SectionItem, Skill } from "../types";

type Tab = "header" | "education" | "groups" | "items" | "skills";
const TABS: [Tab, string][] = [
  ["header", "Header"],
  ["education", "Education"],
  ["groups", "Roles & projects"],
  ["items", "Section items"],
  ["skills", "Skills"],
];

interface FieldDef {
  key: string;
  label: string;
  options?: [string, string][];
  required?: boolean;
  max?: number;
}

function HeaderTab() {
  const { data, error, reload } = useLoad(() => api.get<Candidate>("/me"));
  const [draft, setDraft] = useState<Partial<Candidate>>({});
  const [busy, setBusy] = useState(false);

  if (error) return <Banner tone="err">{error}</Banner>;
  if (!data) return <Skeleton />;
  const value = { ...data, ...draft };

  const save = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const { id: _id, ...patch } = value;
      await api.patch("/me", patch);
      setDraft({});
      await reload();
      toast.success("Header saved.");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card max-w-[680px] space-y-4" onSubmit={save}>
      <div>
        <h3>Contact and headline</h3>
        <p className="mt-0.5 text-sm text-muted">Appears at the top of every generated resume.</p>
      </div>

      <Field label="Full name">
        {(p) => <input {...p} value={String(value.name ?? "")} onChange={(e) => setDraft({ ...draft, name: e.target.value })} />}
      </Field>
      <Field label="Headline" help="Optional short line beneath your name.">
        {(p) => <input {...p} value={String(value.headline ?? "")} onChange={(e) => setDraft({ ...draft, headline: e.target.value })} />}
      </Field>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field label="Email">
          {(p) => <input {...p} type="email" value={String(value.email ?? "")} onChange={(e) => setDraft({ ...draft, email: e.target.value })} />}
        </Field>
        <Field label="Phone">
          {(p) => <input {...p} value={String(value.phone ?? "")} onChange={(e) => setDraft({ ...draft, phone: e.target.value })} />}
        </Field>
      </div>

      <Field label="Location">
        {(p) => <input {...p} value={String(value.location ?? "")} onChange={(e) => setDraft({ ...draft, location: e.target.value })} />}
      </Field>

      <div className="card-footer">
        <span className="text-sm text-muted">Saved directly to your account.</span>
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {busy ? "Saving" : "Save header"}
        </button>
      </div>
    </form>
  );
}

function RowForm<T extends { id: number }>({
  title,
  fields,
  initial,
  onSave,
  onCancel,
}: {
  title: string;
  fields: FieldDef[];
  initial?: T;
  onSave: (values: Record<string, string>) => Promise<void>;
  onCancel: () => void;
}) {
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(fields.map((f) => [f.key, String((initial as Record<string, unknown> | undefined)?.[f.key] ?? f.options?.[0]?.[0] ?? "")])),
  );
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      await onSave(values);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card max-w-[680px] space-y-4" onSubmit={submit}>
      <h3>{initial ? `Edit ${title}` : `Add ${title}`}</h3>
      <div className="space-y-4">
        {fields.map((f) => (
          <Field key={f.key} label={f.label}>
            {(p) =>
              f.options ? (
                <select {...p} value={values[f.key]} onChange={(e) => setValues({ ...values, [f.key]: e.target.value })}>
                  {f.options.map(([v, l]) => (
                    <option key={v} value={v}>
                      {l}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  {...p}
                  required={f.required}
                  maxLength={f.max}
                  value={values[f.key]}
                  onChange={(e) => setValues({ ...values, [f.key]: e.target.value })}
                />
              )
            }
          </Field>
        ))}
      </div>
      <div className="card-footer">
        <div className="flex items-center gap-3">
          <button className="btn btn-primary" type="submit" disabled={busy}>
            {busy ? "Saving" : "Save"}
          </button>
          <button className="btn btn-ghost" type="button" onClick={onCancel}>
            Cancel
          </button>
        </div>
      </div>
    </form>
  );
}

function CrudTab<T extends { id: number }>({
  path,
  noun,
  fields,
  summary,
  empty,
  emptyIcon,
}: {
  path: string;
  noun: string;
  fields: FieldDef[];
  summary: (row: T) => { title: string; sub: string; badge?: string };
  empty: string;
  emptyIcon: ReactNode;
}) {
  const { data, error, reload } = useLoad(() => api.get<T[]>(path));
  const [editing, setEditing] = useState<T | "new" | null>(null);
  const [confirm, setConfirm] = useState<number | null>(null);

  const save = async (values: Record<string, string>) => {
    try {
      if (editing === "new") await api.post(path, values);
      else if (editing) await api.put(`${path}/${editing.id}`, values);
      setEditing(null);
      await reload();
      toast.success("Saved.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  const remove = async (id: number) => {
    try {
      await api.del(`${path}/${id}`);
      setConfirm(null);
      await reload();
      toast.success("Removed.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  if (error) return <Banner tone="err">{error}</Banner>;
  if (!data) return <Skeleton />;

  return (
    <div className="space-y-6">
      {editing ? (
        <RowForm
          title={noun}
          fields={fields}
          initial={editing === "new" ? undefined : editing}
          onSave={save}
          onCancel={() => setEditing(null)}
        />
      ) : (
        <div className="flex items-center justify-between gap-3">
          <span className="text-sm tabular-nums text-muted">
            {data.length} {data.length === 1 ? "entry" : "entries"}
          </span>
          <button className="btn btn-primary" onClick={() => setEditing("new")}>
            <Plus size={18} strokeWidth={1.6} /> Add {noun}
          </button>
        </div>
      )}

      {data.length === 0 && !editing && (
        <Empty
          icon={emptyIcon}
          text={empty}
          action={
            <button className="btn btn-secondary" onClick={() => setEditing("new")}>
              <Plus size={18} strokeWidth={1.6} /> Add {noun}
            </button>
          }
        />
      )}

      <div className="space-y-3">
        {data.map((row) => {
          const { title, sub, badge } = summary(row);
          return (
            <div key={row.id} className="card flex flex-wrap items-center justify-between gap-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h3>{title}</h3>
                  {badge && <span className="badge badge-teal">{badge}</span>}
                </div>
                {sub && <p className="mt-1 text-sm text-muted">{sub}</p>}
              </div>
              <div className="flex items-center gap-1.5">
                <button className="btn btn-ghost btn-sm" onClick={() => setEditing(row)}>
                  <Pencil size={15} strokeWidth={1.6} /> Edit
                </button>
                {confirm === row.id ? (
                  <>
                    <button className="btn btn-danger btn-sm" onClick={() => remove(row.id)}>
                      Confirm remove
                    </button>
                    <button className="btn btn-ghost btn-sm" onClick={() => setConfirm(null)}>
                      Keep
                    </button>
                  </>
                ) : (
                  <button className="btn btn-ghost btn-sm" onClick={() => setConfirm(row.id)}>
                    <Trash2 size={15} strokeWidth={1.6} /> Remove
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function SkillsTab() {
  const { data, error, reload } = useLoad(() => api.get<Skill[]>("/skills"));
  const [name, setName] = useState("");

  const add = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.put("/skills", { name: name.trim() });
      setName("");
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Something went wrong.");
    }
  };

  const remove = async (id: number) => {
    try {
      await api.del(`/skills/${id}`);
      await reload();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Something went wrong.");
    }
  };

  if (error) return <Banner tone="err">{error}</Banner>;
  if (!data) return <Skeleton />;

  return (
    <div className="card max-w-[680px] space-y-6">
      <form onSubmit={add} className="flex items-end gap-3">
        <div className="flex-1">
          <Field label="Add a skill" help="Names are matched to a known taxonomy, so spelling variants are fine.">
            {(p) => <input {...p} value={name} maxLength={80} placeholder="e.g. PostgreSQL, TypeScript, Docker" onChange={(e) => setName(e.target.value)} />}
          </Field>
        </div>
        <button className="btn btn-primary mb-6" type="submit" disabled={!name.trim()}>
          <Plus size={18} strokeWidth={1.6} /> Add
        </button>
      </form>

      {data.length === 0 ? (
        <Empty icon={<Wrench size={24} strokeWidth={1.5} />} text="No skills yet. Add the tools and technologies you use." />
      ) : (
        <div className="space-y-2.5">
          <div className="text-sm tabular-nums text-muted">{data.length} skills on your record</div>
          <ul className="flex flex-wrap gap-1.5">
            {data.map((s) => (
              <li key={s.id} className="chip pr-1">
                <span>{s.name}</span>
                <button
                  aria-label={`Remove ${s.name}`}
                  onClick={() => remove(s.id)}
                  className="inline-flex size-[22px] cursor-pointer items-center justify-center rounded text-muted hover:bg-paper-recessed hover:text-ink"
                >
                  <X size={14} />
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function Profile() {
  const [tab, setTab] = useState<Tab>("header");
  const { data: status } = useLoad(async () => {
    const [me, education, groups, items, skills] = await Promise.all([
      api.get<Candidate>("/me"),
      api.get<Education[]>("/education"),
      api.get<Group[]>("/groups"),
      api.get<SectionItem[]>("/section-items"),
      api.get<Skill[]>("/skills"),
    ]);
    return {
      header: Boolean(me.name && me.email),
      education: education.length > 0,
      groups: groups.length > 0,
      items: items.length > 0,
      skills: skills.length > 0,
    };
  });

  return (
    <>
      <PageHead eyebrow="Your record" title="Profile" sub="State who you are once. Work through one section at a time." />
      <div role="tablist" className="tabs">
        {TABS.map(([key, label], i) => (
          <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)} title={`Tab ${i + 1} of ${TABS.length}`}>
            {status?.[key] && <span className="size-[7px] rounded-full bg-teal" aria-hidden="true" />}
            <span>{label}</span>
          </button>
        ))}
      </div>
      <div role="tabpanel">
        {tab === "header" && <HeaderTab />}
        {tab === "education" && (
          <CrudTab<Education>
            path="/education"
            noun="education"
            empty="No education yet. Add a degree or course."
            emptyIcon={<GraduationCap size={24} strokeWidth={1.5} />}
            summary={(r) => ({ title: `${r.degree}, ${r.institution}`, sub: [r.period, r.details].filter(Boolean).join(" · ") })}
            fields={[
              { key: "institution", label: "Institution", required: true, max: 200 },
              { key: "degree", label: "Degree", required: true, max: 200 },
              { key: "period", label: "Period", max: 60 },
              { key: "details", label: "Details", max: 300 },
            ]}
          />
        )}
        {tab === "groups" && (
          <CrudTab<Group>
            path="/groups"
            noun="role or project"
            empty="No roles or projects yet. Add one, then record facts under it."
            emptyIcon={<Briefcase size={24} strokeWidth={1.5} />}
            summary={(r) => ({
              title: r.title,
              badge: r.kind === "role" ? "Role" : "Project",
              sub: [r.org, r.period].filter(Boolean).join(" · "),
            })}
            fields={[
              { key: "kind", label: "Type", options: [["role", "Role"], ["project", "Project"]] },
              { key: "title", label: "Title", required: true, max: 200 },
              { key: "org", label: "Organisation", max: 200 },
              { key: "period", label: "Period", max: 60 },
            ]}
          />
        )}
        {tab === "items" && (
          <CrudTab<SectionItem>
            path="/section-items"
            noun="section item"
            empty="Nothing here yet. Add a publication, certificate or achievement."
            emptyIcon={<Award size={24} strokeWidth={1.5} />}
            summary={(r) => ({ title: r.text, badge: r.section, sub: "" })}
            fields={[
              { key: "section", label: "Section", options: [["achievement", "Achievement"], ["certificate", "Certificate"], ["publication", "Publication"]] },
              { key: "text", label: "Text", required: true, max: 300 },
            ]}
          />
        )}
        {tab === "skills" && <SkillsTab />}
      </div>
    </>
  );
}
