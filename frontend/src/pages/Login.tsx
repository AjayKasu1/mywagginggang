import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function Login() {
  const { user, login } = useAuth();
  const [email, setEmail] = useState("mywagginggang@gmail.com");
  const [password, setPassword] = useState("changeme");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      await login(email, password);
    } catch (e: any) {
      setErr(e?.message || "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 p-4">
      <form onSubmit={submit} className="card p-8 w-full max-w-sm space-y-4">
        <div className="flex items-center gap-3">
          <img src="/logo.png" alt="" className="w-12 h-12 object-contain" onError={(e) => ((e.target as HTMLImageElement).src = "/logo.svg")} />
          <div>
            <h1 className="text-xl font-semibold text-brand-dog">MyWaggingGang</h1>
            <p className="text-xs text-slate-500">Internal operations</p>
          </div>
        </div>
        <div>
          <label className="label">Email</label>
          <input className="input" value={email} onChange={(e) => setEmail(e.target.value)} type="email" required />
        </div>
        <div>
          <label className="label">Password</label>
          <input className="input" value={password} onChange={(e) => setPassword(e.target.value)} type="password" required />
        </div>
        {err && <div className="text-sm text-red-600">{err}</div>}
        <button className="btn-primary w-full justify-center" disabled={busy} type="submit">
          {busy ? "Signing in…" : "Sign in"}
        </button>
        <p className="text-xs text-slate-400 text-center">Default admin: mywagginggang@gmail.com / changeme</p>
      </form>
    </div>
  );
}
