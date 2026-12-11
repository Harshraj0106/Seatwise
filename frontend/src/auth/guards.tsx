import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";

import { useAuth } from "./AuthProvider";

export function RequireAuth({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const location = useLocation();
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  return children;
}

/** Hides admin pages from regular users. The API's 403 is the real guard; this is courtesy. */
export function RequireAdmin({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  if (user?.role !== "admin") {
    return (
      <section className="mx-auto max-w-lg py-16 text-center">
        <h1 className="font-display text-4xl font-bold">Admins only</h1>
        <p className="mt-3 text-ink-soft">You need an admin account to manage events.</p>
      </section>
    );
  }
  return children;
}
