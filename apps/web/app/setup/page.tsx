"use client";

import { FormEvent, useState } from "react";

export default function SetupPage() {
  const [fullName, setFullName] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [setupKey, setSetupKey] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch("/api/bootstrap", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fullName, organizationName, email, password, setupKey }),
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error ?? "Setup failed.");
      window.location.assign("/login?setup=complete");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Setup failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center px-5 py-12">
      <form onSubmit={submit} className="w-full max-w-lg rounded-2xl border border-white/10 bg-slate-900 p-8 shadow-2xl">
        <p className="text-xs uppercase tracking-[.2em] text-indigo-300">One-time secure initialization</p>
        <h1 className="mt-3 text-2xl font-semibold">Create your Super Admin account</h1>
        <p className="mt-2 text-sm leading-6 text-slate-400">This one-time setup creates the platform owner and the first organization. The setup key is checked on the server and is never stored in the browser.</p>
        <label className="mt-6 block text-sm text-slate-300">Full name</label>
        <input required maxLength={120} autoComplete="name" className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm" value={fullName} onChange={e => setFullName(e.target.value)} />
        <label className="mt-4 block text-sm text-slate-300">First organization name</label>
        <input required maxLength={120} className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm" value={organizationName} onChange={e => setOrganizationName(e.target.value)} />
        <label className="mt-4 block text-sm text-slate-300">Administrator email</label>
        <input required type="email" autoComplete="email" className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm" value={email} onChange={e => setEmail(e.target.value)} />
        <label className="mt-4 block text-sm text-slate-300">Password (minimum 12 characters)</label>
        <input required minLength={12} type="password" autoComplete="new-password" className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm" value={password} onChange={e => setPassword(e.target.value)} />
        <label className="mt-4 block text-sm text-slate-300">One-time setup key</label>
        <input required type="password" autoComplete="off" className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm" value={setupKey} onChange={e => setSetupKey(e.target.value)} />
        {message && <p role="alert" className="mt-4 text-sm text-rose-300">{message}</p>}
        <button disabled={busy} className="mt-6 w-full rounded-lg bg-indigo-400 px-4 py-3 text-sm font-semibold text-slate-950 disabled:opacity-50">{busy ? "Creating administrator…" : "Initialize platform"}</button>
        <p className="mt-4 text-xs leading-5 text-amber-200/80">Keep public sign-ups disabled in Supabase Auth. Only the server-side one-time bootstrap route should create the first account.</p>
      </form>
    </main>
  );
}
