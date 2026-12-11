import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import { onSessionExpired, setToken } from "../api/client";
import type { Session, User } from "../api/types";
import { useToast } from "../components/Toast";
import { clearSession, loadSession, saveSession } from "./storage";

type Auth = {
  user: User | null;
  login: (session: Session) => void;
  logout: () => void;
};

const AuthContext = createContext<Auth | null>(null);

export function useAuth() {
  const auth = useContext(AuthContext);
  if (!auth) throw new Error("useAuth must be used inside <AuthProvider>");
  return auth;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queries = useQueryClient();
  const toast = useToast();
  // Read the stored session synchronously so the very first request already carries the token.
  const [session, setSession] = useState<Session | null>(() => {
    const stored = loadSession();
    setToken(stored?.access_token ?? null);
    return stored;
  });

  const login = useCallback((s: Session) => {
    saveSession(s);
    setToken(s.access_token);
    setSession(s);
  }, []);

  const logout = useCallback(() => {
    clearSession();
    setToken(null);
    setSession(null);
    queries.clear(); // never show one person's cached bookings to the next
  }, [queries]);

  useEffect(() => {
    onSessionExpired(() => {
      logout();
      toast("Your session has ended. Log in again.", "error");
    });
  }, [logout, toast]);

  return <AuthContext.Provider value={{ user: session?.user ?? null, login, logout }}>{children}</AuthContext.Provider>;
}
