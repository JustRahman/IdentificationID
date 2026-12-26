"use client";

import { useState, type FormEvent } from "react";
import { api } from "@/services/api";
import { useAuth, type AuthTokens } from "@/lib/auth";
import { Button } from "@/components/ui";
import { Field, FormError, Notice, PageHeader, Panel, inputClass } from "@/components/app";

export default function SettingsPage() {
  const { applyTokens } = useAuth();
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [saving, setSaving] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setDone(false);
    if (password !== confirm) {
      setError("Passwords do not match");
      return;
    }
    setSaving(true);
    try {
      const tokens = await api.post<AuthTokens>("/auth/password/change", {
        current_password: current,
        new_password: password,
      });
      await applyTokens(tokens);
      setCurrent("");
      setPassword("");
      setConfirm("");
      setDone(true);
    } catch (err) {
      setError((err as { error?: { message?: string } })?.error?.message || "Could not change your password. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div>
      <PageHeader title="Settings" />
      <Panel title="Change password" description="This signs you out on your other devices." className="max-w-xl">
        <form onSubmit={submit} className="space-y-4">
          {done && <Notice tone="success">Your password was changed.</Notice>}
          <FormError>{error}</FormError>
          <Field label="Current password" htmlFor="current-password">
            <input id="current-password" type="password" required autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} className={inputClass} />
          </Field>
          <Field label="New password" htmlFor="new-password" help="At least 10 characters">
            <input id="new-password" type="password" required minLength={10} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} className={inputClass} />
          </Field>
          <Field label="Confirm new password" htmlFor="confirm-password">
            <input id="confirm-password" type="password" required autoComplete="new-password" value={confirm} onChange={(e) => setConfirm(e.target.value)} className={inputClass} />
          </Field>
          <Button type="submit" disabled={saving}>{saving ? "Saving..." : "Change password"}</Button>
        </form>
      </Panel>
    </div>
  );
}
