export interface Candidate {
  id: number;
  name: string;
  email: string;
  phone: string;
  headline: string;
  location: string;
}
export type ProfilePatch = Partial<Omit<Candidate, "id">>;

export interface Education {
  id: number;
  institution: string;
  degree: string;
  period: string;
  details: string;
}
export interface Group {
  id: number;
  kind: "project" | "role";
  title: string;
  org: string;
  period: string;
}
export interface Fact {
  id: number;
  group_id: number;
  action_verb: string;
  what: string;
  how: string;
  tools: string[];
  metric_text: string;
  canonical_text: string;
  indexed: boolean;
}
export interface FactIn {
  group_id: number;
  action_verb: string;
  what: string;
  how: string;
  tools: string[];
  metric_text: string;
}
export interface Tag {
  skill_id: number;
  name: string;
  confirmed: boolean;
}
export interface Skill {
  id: number;
  name: string;
  group: string;
}
export type SectionKind = "publication" | "certificate" | "achievement";
export interface SectionItem {
  id: number;
  section: SectionKind;
  text: string;
  indexed: boolean;
}

export interface Requirement {
  text: string;
  importance: string;
  weight?: number;
  skills?: string[];
}
export interface JobSummary {
  id: number;
  title: string;
  family: string;
  seniority: string;
  created_at: string;
}
export interface ResumeSummary {
  id: number;
  version: number;
  coverage: number;
  created_at: string;
}
export interface Job {
  id: number;
  family: string;
  seniority: string;
  parsed: { title?: string; requirements?: Requirement[] };
}

export interface Bullet {
  id: number;
  text: string;
  original: string;
  source: "rewritten" | "original";
  validators: Record<"V1" | "V2" | "V3" | "V4", boolean>;
  covers: { requirement: string }[];
  closest_requirement?: { requirement: string };
}
export interface Snapshot {
  header: Omit<Candidate, "id">;
  education: Omit<Education, "id">[];
  skills: { group: string; names: string[] }[];
  groups: { kind: string; title: string; org: string; period: string; bullets: Bullet[] }[];
  sections: { title: string; items: string[] }[];
  requirements: Requirement[];
  coverage: { percent: number; gaps: { requirement: string; reason: string }[] };
  ats_text_recoverable: boolean;
}
export interface Resume {
  id: number;
  job_id: number;
  version: number;
  coverage: number;
  snapshot: Snapshot;
}
