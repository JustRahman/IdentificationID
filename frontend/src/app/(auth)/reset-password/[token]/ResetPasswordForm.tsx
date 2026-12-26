"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { api } from "@/services/api";
import { Button, ButtonLink } from "@/components/ui/Button";
import { Field, FormError, Notice, inputClass } from "@/components/app";

export default function ResetPasswordForm({ token }: { token: string }) {
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [saving, setSaving] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (password !== confirm) {
      setError("Passwords do not match");
      return;
    }
    setSaving(true);
    try {
      await api.post("/auth/password/reset", { token, new_password: password });
      setDone(true);
    } catch (err) {
      setError((err as { error?: { message?: string } })?.error?.message || "Could not update your password. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <h1 className="text-xl font-semibold tracking-tight text-slate-900 mb-7 text-center">Choose a new password</h1>
      {done ? (
        <>
          <Notice tone="success" className="mb-5">Password updated. You can log in now.</Notice>
          <ButtonLink href="/login" className="w-full">Log in</ButtonLink>
        </>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <FormError>{error}</FormError>
          <Field label="New password" htmlFor="reset-password" help="At least 10 characters">
            <input id="reset-password" type="password" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} className={inputClass} />
          </Field>
          <Field label="Confirm new password" htmlFor="reset-confirm">
            <input id="reset-confirm" type="password" required autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} className={inputClass} />
          </Field>
          <Button type="submit" className="w-full" disabled={saving}>{saving ? "Saving..." : "Save new password"}</Button>
          <p className="text-center text-sm">
            <Link href="/forgot-password" className="text-accent font-medium hover:underline">Request a new link</Link>
          </p>
        </form>
      )}
    </div>
  );
}
