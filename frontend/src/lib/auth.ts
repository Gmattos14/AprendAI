import Cookies from "js-cookie";
import type { LoginResponse } from "@/types/auth";

const TOKEN_KEY = "access_token";

interface TokenPayload {
  sub: string;
  school_id: string;
  role: string;
  exp: number;
}

export function saveToken(loginResponse: LoginResponse): void {
  try {
    // Salvar em localStorage primeiro (mais confiável no lado do cliente)
    if (typeof window !== "undefined") {
      localStorage.setItem(TOKEN_KEY, loginResponse.access_token);
    }
    
    // Também salvar em cookie
    Cookies.set(TOKEN_KEY, loginResponse.access_token, {
      expires: loginResponse.expires_in / 86400,
      secure: process.env.NODE_ENV === "production",
      sameSite: "lax",
    });
  } catch (error) {
    console.error("Erro ao salvar token:", error);
  }
}

export function removeToken(): void {
  try {
    if (typeof window !== "undefined") {
      localStorage.removeItem(TOKEN_KEY);
    }
    Cookies.remove(TOKEN_KEY);
  } catch (error) {
    console.error("Erro ao remover token:", error);
  }
}

export function getToken(): string | undefined {
  try {
    // Tentar localStorage primeiro (mais confiável no lado do cliente)
    if (typeof window !== "undefined") {
      const token = localStorage.getItem(TOKEN_KEY);
      if (token) {
        return token;
      }
    }
    
    return Cookies.get(TOKEN_KEY);
  } catch (error) {
    console.error("Erro ao obter token:", error);
    return undefined;
  }
}

export function isAuthenticated(): boolean {
  return !!getToken();
}

function decodeTokenPayload(token: string): TokenPayload | null {
  try {
    const [, payloadBase64] = token.split(".");
    if (!payloadBase64) return null;

    const payloadJson = atob(payloadBase64.replace(/-/g, "+").replace(/_/g, "/"));
    return JSON.parse(payloadJson) as TokenPayload;
  } catch {
    return null;
  }
}

export function getUserRole(): string | null {
  const token = getToken();
  if (!token) return null;
  return decodeTokenPayload(token)?.role ?? null;
}
