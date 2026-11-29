import { X } from "lucide-react";
import { useState, type FormEvent } from "react";
import { api } from "../api";
import { useToast } from "../components/feedback";
import { Banner, Empty, Field, PageHead, Skeleton } from "../components/ui";
import { useLoad } from "../hooks";
import type { Candidate, Education, Group, SectionItem, Skill } from "../types";

type Tab = "header" | "education" | "groups" | "items" | "skills";
const TABS: [Tab, string][] = [
  ["header", "Header"],
  ["education", "Education"],
  ["groups", "Groups"],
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
  const toast = useToast();
  const { data, error, reload } = useLoad(() => api.get<Candidate>("/me"));
  const [draft, setDraft] = useState<Partial<Candidate>>({});
  if (error) return <Banner tone="err">{error}</Banner>;
  if (!data) return <Skeleton />;
  const value = { ...data, ...draft };
  const fields: [keyof Candidate, string][] = [
    ["name", "Full name"],
    ["headline", "Headline"],
    ["email", "Email"],
    ["phone", "Phone"],
    ["location", "Location"],
  ];
  const save = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const { id: _id, ...patch } = value;
      await api.patch("/me", patch);
      setDraft({});
      await reload();
      toast("ok", "Header saved.");
    } catch (err) {
      toast("err", err instanceof Error ? err.message : "Something went wrong.");
    }
  };
  return (
    <form className="form-col" onSubmit={save}>
      {fields.map(([k, label]) => (
        <Field key={k} label={label}>
          {(p) => <input {...p} value={String(value[k] ?? "")} onChange={(e) => setDraft({ ...draft, [k]: e.target.value })} />}
        </Field>
      ))}
      <div className="row" style={{ marginTop: 24 }}>
        <button className="btn btn-primary" type="submit">
          Save
        </button>
      </div>
    </form>
  );
}

function RowForm<T extends { id: number }>({
  fields,
  initial,
  onSave,
  onCancel,
}: {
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
    <form className="card form-col" onSubmit={submit}>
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
              <input {...p} required={f.required} maxLength={f.max} value={values[f.key]} onChange={(e) => setValues({ ...values, [f.key]: e.target.value })} />
            )
          }
        </Field>
      ))}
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

function CrudTab<T extends { id: number }>({
  path,
  fields,
  summary,
  empty,
}: {
  path: string;
  fields: FieldDef[];
  summary: (row: T) => [string, string];
  empty: string;
}) {
  const toast = useToast();
  const { data, error, reload } = useLoad(() => api.get<T[]>(path));
  const [editing, setEditing] = useState<T | "new" | null>(null);
  const [confirm, setConfirm] = useState<number | null>(null);

  const save = async (values: Record<string, string>) => {
    try {
      if (editing === "new") await api.post(path, values);
      else if (editing) await api.put(`${path}/${editing.id}`, values);
      setEditing(null);
      await reload();
      toast("ok", "Saved.");
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };
  const remove = async (id: number) => {
    try {
      await api.del(`${path}/${id}`);
      setConfirm(null);
      await reload();
      toast("ok", "Removed.");
    } catch (e) {
      toast("err", e instanceof Error ? e.message : "Something went wrong.");
    }
  };

  if (error) return <Banner tone="err">{error}</Banner>;
  if (!data) return <Skeleton />;
  return (
    <div className="stack">
      {editing ? (
        <RowForm fields={fields} initial={editing === "new" ? undefined : editing} onSave={save} onCancel={() => setEditing(null)} />
      ) : (
        <button className="btn btn-primary" onClick={() => setEditing("new")}>
          Add
        </button>
      )}
      {data.length === 0 && !editing && <Empty icon={<X size={32} strokeWidth={1.5} />} text={empty} />}
      {data.map((row) => {
        const [title, sub] = summary(row);
        return (
          <div key={row.id} className="card row between">
            <div>
              <h3>{title}</h3>
              <p className="muted small">{sub}</p>
            </div>
            <div className="row">
              <button className="btn btn-ghost" onClick={() => setEditing(row)}>
                Edit
              </button>
              {confirm === row.id ? (
                <>
                  <button className="btn btn-danger" onClick={() => remove(row.id)}>
                    Remove
                  </button>
                  <button className="btn btn-ghost" onClick={() => setConfirm(null)}>
                    Keep
                  </button>
                </>
              ) : (
                <button className="btn btn-ghost" onClick={() => setConfirm(row.id)}>
                  Remove
                </button>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function SkillsTab() {
  const toast = useToast();
  const { data, error, reload } = useLoad(() => api.get<Skill[]>("/skills"));
  const [name, setName] = useState("");
  const add = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.put("/skills", { name: name.trim() });
      setName("");
      await reload();
    } catch (err) {
      toast("err", err instanceof Error ? err.message : "Something went wrong.");
    }
  };
  const remove = async (id: number) => {
    try {
      await api.del(`/skills/${id}`);
      await reload();
    } catch (err) {
      toast("err", err instanceof Error ? err.message : "Something went wrong.");
    }
  };
  if (error) return <Banner tone="err">{error}</Banner>;
  if (!data) return <Skeleton />;
  return (
    <div className="form-col stack">
      <form onSubmit={add} className="row" style={{ alignItems: "flex-end" }}>
        <div style={{ flex: 1 }}>
          <Field label="Add a skill" help="Names are matched to a known list, so spelling variants are fine.">
            {(p) => <input {...p} value={name} maxLength={80} onChange={(e) => setName(e.target.value)} />}
          </Field>
        </div>
        <button className="btn btn-primary" type="submit" disabled={!name.trim()}>
          Add
        </button>
      </form>
      {data.length === 0 ? (
        <p className="muted">No skills yet. Add what you use.</p>
      ) : (
        <ul className="chips" style={{ listStyle: "none", padding: 0, margin: 0 }}>
          {data.map((s) => (
            <li key={s.id} className="chip">
              {s.name}
              <button aria-label={`Remove ${s.name}`} onClick={() => remove(s.id)}>
                <X size={16} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function Profile() {
  const [tab, setTab] = useState<Tab>("header");
  return (
    <>
      <PageHead title="Profile" sub="State who you are once. One tab at a time." />
      <div role="tablist" className="tabs">
        {TABS.map(([key, label], i) => (
          <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)} title={`Tab ${i + 1} of ${TABS.length}`}>
            {label}
          </button>
        ))}
      </div>
      <div role="tabpanel">
        {tab === "header" && <HeaderTab />}
        {tab === "education" && (
          <CrudTab<Education>
            path="/education"
            empty="No education yet. Add a degree or course."
            summary={(r) => [`${r.degree}, ${r.institution}`, r.period]}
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
            empty="No roles or projects yet. Add one, then record facts under it."
            summary={(r) => [r.title, [r.kind, r.org, r.period].filter(Boolean).join(" · ")]}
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
            empty="Nothing here yet. Add a publication, certificate or achievement."
            summary={(r) => [r.text, r.section]}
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
