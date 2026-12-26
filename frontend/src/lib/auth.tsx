"use client";

import {
  createContext,
  useContext,
  useEffect,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import { useRouter } from "next/navigation";
import { stopActing } from "@/lib/acting";
import type { User } from "@/types";

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
}

interface AuthContextType {
  user: User | null;
  loading: boolean;
  /** Returns an mfa_token when a 2-step code is still needed (admins). */
  login: (email: string, password: string) => Promise<{ mfaToken?: string }>;
  loginMfa: (mfaToken: string, code: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  /** Sign this browser in with tokens the server just issued (claim, password change). */
  applyTokens: (tokens: AuthTokens) => Promise<User | null>;
  logout: () => void;
  token: string | null;
}

const AuthContext = createContext<AuthContextType | null>(null);

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  const fetchUser = useCallback(async (accessToken: string): Promise<User | null> => {
    try {
      const res = await fetch(`${API_BASE}/auth/me`, {
        headers: { Authorization: `Bearer ${accessToken}` },
      });
      if (res.ok) {
        const data: User = await res.json();
        setUser(data);
        return data;
      }
    } catch {
      // ignore
    }
    return null;
  }, []);

  // Refresh tokens
  const refreshTokens = useCallback(async () => {
    const refresh = localStorage.getItem("refresh_token");
    if (!refresh) return false;

    try {
      const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refresh }),
      });
      if (res.ok) {
        const tokens: AuthTokens = await res.json();
        localStorage.setItem("access_token", tokens.access_token);
        localStorage.setItem("refresh_token", tokens.refresh_token);
        setToken(tokens.access_token);
        return !!(await fetchUser(tokens.access_token));
      }
    } catch {
      // ignore
    }
    return false;
  }, [fetchUser]);

  // Init: check stored tokens
  useEffect(() => {
    async function init() {
      const stored = localStorage.getItem("access_token");
      if (stored) {
        setToken(stored);
        const fetchedUser = await fetchUser(stored);
        if (!fetchedUser) {
          const refreshed = await refreshTokens();
          if (!refreshed) {
            localStorage.removeItem("access_token");
            localStorage.removeItem("refresh_token");
          }
        }
      }
      setLoading(false);
    }
    init();
  }, [fetchUser, refreshTokens]);

  const login = async (email: string, password: string) => {
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error?.message || "Login failed");
    }
    const data: AuthTokens & { mfa_required?: boolean; mfa_token?: string } = await res.json();
    if (data.mfa_required && data.mfa_token) return { mfaToken: data.mfa_token };
    await finishLogin(data);
    return {};
  };

  const applyTokens = async (tokens: AuthTokens) => {
    stopActing();
    localStorage.setItem("access_token", tokens.access_token);
    localStorage.setItem("refresh_token", tokens.refresh_token);
    setToken(tokens.access_token);
    return fetchUser(tokens.access_token);
  };

  const finishLogin = async (tokens: AuthTokens) => {
    const loggedInUser = await applyTokens(tokens);
    router.push(loggedInUser?.role === "admin" ? "/admin/companies" : "/dashboard");
  };

  const loginMfa = async (mfaToken: string, code: string) => {
    const res = await fetch(`${API_BASE}/auth/login/mfa`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mfa_token: mfaToken, code }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error?.message || "Wrong code");
    }
    await finishLogin(await res.json());
  };

  const register = async (email: string, password: string) => {
    const res = await fetch(`${API_BASE}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.error?.message || "Registration failed");
    }
    await applyTokens(await res.json());
    router.push("/dashboard");
  };

  const logout = () => {
    stopActing();
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    setUser(null);
    setToken(null);
    router.push("/login");
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, loginMfa, register, applyTokens, logout, token }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
