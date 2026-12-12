"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      const supabase = createClient();
      const { error } = await supabase.auth.signInWithPassword({ email, password });
      if (error) throw error;
      window.location.assign("/");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to sign in.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center px-5 py-12">
      <form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-white/10 bg-slate-900 p-8 shadow-2xl">
        <p className="text-xs uppercase tracking-[.2em] text-indigo-300">AI Marketing OS</p>
        <h1 className="mt-3 text-2xl font-semibold">Welcome back</h1>
        <p className="mt-2 text-sm text-slate-400">Sign in to your organization workspace.</p>
        <label className="mt-7 block text-sm text-slate-300">Email</label>
        <input className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm outline-none focus:border-indigo-400" type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} />
        <label className="mt-5 block text-sm text-slate-300">Password</label>
        <input className="mt-2 w-full rounded-lg border border-white/10 bg-slate-950 px-3 py-3 text-sm outline-none focus:border-indigo-400" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />
        {message && <p role="alert" className="mt-4 text-sm text-rose-300">{message}</p>}
        <button disabled={busy} className="mt-6 w-full rounded-lg bg-indigo-400 px-4 py-3 text-sm font-semibold text-slate-950 disabled:opacity-50">{busy ? "Signing in…" : "Sign in"}</button>
        <p className="mt-5 text-center text-xs text-slate-400">Initial administrator setup? <Link className="text-indigo-300 hover:underline" href="/setup">Open secure setup</Link></p>
      </form>
    </main>
  );
}
