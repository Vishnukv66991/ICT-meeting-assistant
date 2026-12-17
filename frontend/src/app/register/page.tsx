'use client';

import Link from 'next/link';
import { Sparkles, ShieldCheck } from 'lucide-react';

export default function RegisterPage() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-12">
      <section className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 text-center shadow-sm">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-md">
          <Sparkles className="h-6 w-6" />
        </div>
        <h1 className="mt-5 text-xl font-extrabold tracking-tight text-slate-900">
          Workspace access is invitation-only
        </h1>
        <p className="mt-2 text-sm leading-6 text-slate-600">
          To protect meeting records and employee data, new accounts are provisioned by a workspace administrator.
        </p>
        <div className="mt-5 flex items-center justify-center gap-2 rounded-lg bg-slate-50 px-4 py-3 text-xs text-slate-600">
          <ShieldCheck className="h-4 w-4 shrink-0 text-indigo-600" />
          Your role and meeting access will be assigned by your administrator.
        </div>
        <Link
          href="/login"
          className="mt-6 inline-flex items-center justify-center rounded-lg bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white transition hover:bg-indigo-700"
        >
          Return to sign in
        </Link>
      </section>
    </main>
  );
}
