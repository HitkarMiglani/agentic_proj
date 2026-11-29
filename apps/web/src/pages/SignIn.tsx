import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, token } from "../api";
import { Banner, Field } from "../components/ui";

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
    <div className="centered">
      <form className="card stack" onSubmit={submit}>
        <h1>{signup ? "Create your account" : "Sign in"}</h1>
        <p className="muted">
          We store the facts you enter and the resumes built from them. Nothing is shared, and you can export or delete
          it all from Account.
        </p>
        {error && <Banner tone="err">{error}</Banner>}
        <div>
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
        <button className="btn btn-primary" type="submit" disabled={busy}>
          {signup ? "Create account" : "Sign in"}
        </button>
        <button className="btn btn-ghost" type="button" onClick={() => setMode(signup ? "login" : "signup")}>
          {signup ? "I already have an account" : "Create an account"}
        </button>
      </form>
    </div>
  );
}
