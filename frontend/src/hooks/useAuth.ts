"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import api from "@/lib/api";
import { saveToken, removeToken, isAuthenticated } from "@/lib/auth";
import { getApiErrorMessage } from "@/lib/errors";
import type { LoginRequest, LoginResponse, SignupRequest, SignupResponse } from "@/types/auth";

export function useAuth() {
  const router = useRouter();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const signup = useCallback(async (data: SignupRequest): Promise<SignupResponse | null> => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<SignupResponse>("/auth/signup", data);
      return res.data;
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Erro ao criar conta"));
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const login = useCallback(async (data: LoginRequest): Promise<boolean> => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.post<LoginResponse>("/auth/login", data);
      saveToken(res.data);
      return true;
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Email ou senha incorretos"));
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore errors
    }
    removeToken();
    router.push("/login");
  }, [router]);

  return { signup, login, logout, loading, error, isAuthenticated: isAuthenticated() };
}
