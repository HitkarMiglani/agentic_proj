import { CheckCircle2, FileCheck2, Lock, SlidersHorizontal } from "lucide-react";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, token } from "../api";
import { Banner, BrandMark, Field } from "../components/ui";

const PILLARS = [
  { icon: FileCheck2, title: "Stored facts only", text: "Every bullet on the page traces directly back to what you entered." },
  { icon: SlidersHorizontal, title: "Deterministic selection", text: "An exact solver chooses what fits one page for each role." },
  { icon: CheckCircle2, title: "Every figure verified", text: "Numbers, tools and action verbs are checked against your record." },
];

export function SignIn() {
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const signup = mode === "signup";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const body = signup ? { email, password, name } : { email, password };
      const res = await api.post<{ access_token: string }>(`/auth/${mode}`, body);
      token.set(res.access_token);
      navigate("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="grid min-h-screen grid-cols-1 bg-paper lg:grid-cols-[minmax(320px,400px)_1fr]">
      <header className="flex items-center gap-3 border-b border-rail-line bg-rail px-5 py-3.5 text-white lg:hidden">
        <BrandMark />
        <div>
          <div className="font-serif text-lg font-semibold leading-[22px] tracking-[-0.015em]">KnapResume</div>
          <div className="text-xs text-rail-muted">Fact-grounded resumes</div>
        </div>
      </header>

      <section
        className="order-3 flex flex-col justify-between gap-8 border-t border-rail-line bg-rail px-5 py-7 text-white lg:order-1 lg:border-r lg:border-t-0 lg:px-8 lg:py-9"
        aria-label="About KnapResume"
      >
        <div className="hidden items-center gap-3 lg:flex">
          <BrandMark />
          <div>
            <div className="font-serif text-lg font-semibold leading-[22px] tracking-[-0.015em]">KnapResume</div>
            <div className="text-xs text-rail-muted">Fact-grounded resumes</div>
          </div>
        </div>

        <div className="space-y-4">
          <h1 className="text-2xl leading-8 text-white lg:text-[30px] lg:leading-[38px]">
            Your record, shaped for each role.
          </h1>
          <p className="text-[14.5px] leading-[22px] text-rail-muted">
            Enter your experience once. Paste a job description and get a single-page, ATS-safe PDF built strictly from
            your own facts.
          </p>
          <ul className="space-y-3 pt-2">
            {PILLARS.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex items-start gap-3 rounded-xl border border-rail-line bg-rail-elevated px-3.5 py-3">
                <div className="grid size-8 shrink-0 place-items-center rounded-lg bg-teal/30 text-[#9dd4cf]" aria-hidden="true">
                  <Icon size={17} strokeWidth={1.7} />
                </div>
                <div>
                  <strong className="block text-sm font-semibold leading-5 text-white">{title}</strong>
                  <span className="mt-0.5 block text-[13px] leading-[18px] text-rail-muted">{text}</span>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <div className="flex items-start gap-2 border-t border-rail-line pt-4 text-[12.5px] leading-[18px] text-rail-muted">
          <Lock size={15} strokeWidth={1.6} className="mt-0.5 shrink-0" />
          <span>No ads, no third-party trackers. Export or delete your data anytime.</span>
        </div>
      </section>

      <main className="order-2 grid place-items-center bg-paper px-4 py-7 lg:px-6 lg:py-9">
        <form className="card w-full max-w-[440px] p-6 sm:p-8" onSubmit={submit}>
          <div className="mb-6 grid grid-cols-2 rounded-lg border border-line-subtle bg-paper-recessed p-1" role="group" aria-label="Account mode">
            {(["login", "signup"] as const).map((m) => (
              <button
                key={m}
                type="button"
                aria-pressed={mode === m}
                onClick={() => {
                  setMode(m);
                  setError(undefined);
                }}
                className="h-[34px] cursor-pointer rounded-md text-[13.5px] font-medium text-muted transition hover:text-ink aria-pressed:bg-card aria-pressed:text-ink aria-pressed:shadow-xs"
              >
                {m === "login" ? "Sign in" : "Create account"}
              </button>
            ))}
          </div>

          <div className="mb-5 space-y-1.5">
            <div className="text-[12.5px] font-medium tracking-[0.02em] text-teal">
              {signup ? "Get started" : "Account access"}
            </div>
            <h2>{signup ? "Create your account" : "Sign in to KnapResume"}</h2>
            <p className="text-sm text-muted">
              We store the facts you enter and the resumes built from them. Nothing is shared, and you can export or
              delete it all from Account.
            </p>
          </div>

          {error && <Banner tone="err">{error}</Banner>}

          <div className="space-y-4">
            {signup && (
              <Field label="Full name">
                {(p) => <input {...p} autoComplete="name" value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />}
              </Field>
            )}
            <Field label="Email">
              {(p) => <input {...p} type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} />}
            </Field>
            <Field label="Password" help={signup ? "At least 8 characters." : undefined}>
              {(p) => (
                <input
                  {...p}
                  type="password"
                  required
                  minLength={signup ? 8 : undefined}
                  autoComplete={signup ? "new-password" : "current-password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              )}
            </Field>
          </div>

          <button className="btn btn-primary mt-6 w-full" type="submit" disabled={busy}>
            {busy ? (signup ? "Creating account" : "Signing in") : signup ? "Create account" : "Sign in"}
          </button>
        </form>
      </main>
    </div>
  );
}
