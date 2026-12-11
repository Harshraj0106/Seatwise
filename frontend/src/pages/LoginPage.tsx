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

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from ?? "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Errors<"email" | "password">>({});

  const signIn = useMutation({
    mutationFn: () => api<Session>("/api/auth/login", { method: "POST", body: { email: email.trim(), password } }),
    onSuccess: (session) => {
      login(session);
      navigate(from, { replace: true });
    },
  });

  if (user) return <Navigate to={from} replace />;

  function submit(e: FormEvent) {
    e.preventDefault();
    const found = { email: emailError(email), password: password ? undefined : "Enter your password" };
    setErrors(found);
    if (!hasErrors(found)) signIn.mutate();
  }

  return (
    <AuthLayout
      title="Log in"
      footer={
        <>
          New here?{" "}
          <Link to="/register" state={{ from }} className="font-semibold text-ink underline underline-offset-4">
            Create an account
          </Link>
        </>
      }
    >
      <form onSubmit={submit} noValidate className="space-y-5">
        {signIn.error && (
          <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2.5 text-sm font-medium text-danger">
            {signIn.error instanceof ApiError ? signIn.error.message : "Something went wrong. Try again."}
          </p>
        )}
        <Field
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          error={errors.email}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={errors.password}
        />
        <Button type="submit" busy={signIn.isPending} className="w-full">
          Log in
        </Button>
      </form>
    </AuthLayout>
  );
}
