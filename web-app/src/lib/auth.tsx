"use client";

/**
 * Client-side auth state. The JWT is kept in localStorage and attached by
 * api-client.ts on every request.
 *
 * Security tradeoff, stated plainly: localStorage is readable by any JS running
 * on the page, so it's vulnerable to XSS in a way an httpOnly cookie set by a
 * server-side BFF is not. That's the right architecture for a production
 * MediLink deployment (a Next.js route handler that proxies login and sets an
 * httpOnly, Secure, SameSite=strict cookie). This build uses localStorage to
 * keep the auth flow simple and fully client-side for now; swapping to a
 * cookie-based BFF later only touches this file and api-client.ts, not the
 * pages that call useAuth().
 */

import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { jwtDecode } from "jwt-decode";

import { api } from "@/lib/api-client";
import type { JwtClaims } from "@/lib/types";

interface AuthContextValue {
  token: string | null;
  claims: JwtClaims | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<JwtClaims>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

const TOKEN_KEY = "medilink_token";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    setToken(window.localStorage.getItem(TOKEN_KEY));
    setIsLoading(false);
  }, []);

  const claims = useMemo<JwtClaims | null>(() => {
    if (!token) return null;
    try {
      const decoded = jwtDecode<JwtClaims>(token);
      if (decoded.exp * 1000 < Date.now()) return null;
      return decoded;
    } catch {
      return null;
    }
  }, [token]);

  async function login(email: string, password: string): Promise<JwtClaims> {
    const result = await api.post<{ access_token: string }>("/identity/auth/login", { email, password });
    window.localStorage.setItem(TOKEN_KEY, result.access_token);
    setToken(result.access_token);
    return jwtDecode<JwtClaims>(result.access_token);
  }

  function logout() {
    window.localStorage.removeItem(TOKEN_KEY);
    setToken(null);
  }

  return <AuthContext.Provider value={{ token, claims, isLoading, login, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
