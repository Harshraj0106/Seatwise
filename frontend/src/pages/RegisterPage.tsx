import { useMutation } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router";

import { api, ApiError } from "../api/client";
import type { Session } from "../api/types";
import { useAuth } from "../auth/AuthProvider";
import { Button } from "../components/Button";
import { Field } from "../components/Field";
import { emailError, hasErrors, type Errors } from "../lib/validate";
import { AuthLayout } from "./AuthLayout";

type Key = "name" | "email" | "password";

export function RegisterPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";

  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [errors, setErrors] = useState<Errors<Key>>({});

  const signUp = useMutation({
    mutationFn: () =>
      api<Session>("/api/auth/register", {
        method: "POST",
        body: { name: form.name.trim(), email: form.email.trim(), password: form.password },
      }),
    onSuccess: (session) => {
      login(session);
      navigate(from, { replace: true });
    },
    onError: (err) => {
      if (!(err instanceof ApiError)) return;
      // A taken email is a 409, not a field error from the API; show it on the field anyway.
      if (err.code === "EMAIL_TAKEN") setErrors({ email: err.message });
      else setErrors(err.fieldErrors);
    },
  });

  if (user) return <Navigate to={from} replace />;

  const set = (key: Key) => (e: { target: { value: string } }) => setForm((f) => ({ ...f, [key]: e.target.value }));

  function submit(e: FormEvent) {
    e.preventDefault();
    const found: Errors<Key> = {
      name: form.name.trim() ? undefined : "Enter your name",
      email: emailError(form.email),
      password:
        form.password.length >= 8
          ? new TextEncoder().encode(form.password).length > 72
            ? "Use at most 72 bytes"
            : undefined
          : "Use at least 8 characters",
    };
    setErrors(found);
    if (!hasErrors(found)) signUp.mutate();
  }

  const otherError = signUp.error instanceof ApiError && !signUp.error.errors.length && signUp.error.code !== "EMAIL_TAKEN";

  return (
    <AuthLayout
      title="Create an account"
      footer={
        <>
          Already have one?{" "}
          <Link to="/login" state={{ from }} className="font-semibold text-ink underline underline-offset-4">
            Log in
          </Link>
        </>
      }
    >
      <form onSubmit={submit} noValidate className="space-y-5">
        {otherError && (
          <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2.5 text-sm font-medium text-danger">
            {(signUp.error as ApiError).message}
          </p>
        )}
        <Field label="Name" autoComplete="name" value={form.name} onChange={set("name")} error={errors.name} />
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          value={form.email}
          onChange={set("email")}
          error={errors.email}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="new-password"
          value={form.password}
          onChange={set("password")}
          error={errors.password}
          hint="At least 8 characters"
        />
        <Button type="submit" busy={signUp.isPending} className="w-full">
          Create account
        </Button>
      </form>
    </AuthLayout>
  );
}
