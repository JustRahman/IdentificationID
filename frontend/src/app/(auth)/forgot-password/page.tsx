"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { api } from "@/services/api";
import { Button } from "@/components/ui/Button";
import { Field, FormError, Notice, inputClass } from "@/components/app";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setSending(true);
    setError("");
    try {
      await api.post("/auth/password/forgot", { email: email.trim() });
      setSent(true);
    } catch (err) {
      setError((err as { error?: { message?: string } })?.error?.message || "Could not send the link. Please try again.");
    } finally {
      setSending(false);
    }
  }

  return (
    <div>
      <h1 className="text-xl font-semibold tracking-tight text-slate-900 mb-1 text-center">Forgot password?</h1>
      <p className="text-sm text-slate-500 text-center mb-7">Enter your email and we will send you a link to choose a new one.</p>
      {sent ? (
        <Notice tone="success">
          If this email exists, we sent a link. It works once and expires in 1 hour. Please also check your spam folder.
        </Notice>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <FormError>{error}</FormError>
          <Field label="Email" htmlFor="forgot-email">
            <input id="forgot-email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} className={inputClass} />
          </Field>
          <Button type="submit" className="w-full" disabled={sending}>{sending ? "Sending..." : "Send reset link"}</Button>
        </form>
      )}
      <p className="mt-6 text-center text-sm">
        <Link href="/login" className="text-accent font-medium hover:underline">Back to log in</Link>
      </p>
    </div>
  );
}
