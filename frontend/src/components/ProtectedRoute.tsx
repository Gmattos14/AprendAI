"use client";

import { ReactNode, useEffect, useState, useRef } from "react";
import { useRouter } from "next/navigation";
import { getToken } from "@/lib/auth";

interface ProtectedRouteProps {
  children: ReactNode;
}

/**
 * Componente que protege rotas verificando autenticação.
 * Não mostra nada enquanto verifica para evitar flicker.
 */
export function ProtectedRoute({ children }: ProtectedRouteProps) {
  const router = useRouter();
  const [canRender, setCanRender] = useState(false);
  const [isCheckingAuth, setIsCheckingAuth] = useState(true);
  const checkRef = useRef(false);

  useEffect(() => {
    // Protege contra múltiplas execuções
    if (checkRef.current) return;
    checkRef.current = true;

    // Pequeno delay para garantir que localStorage foi carregado
    const timer = setTimeout(() => {
      try {
        const token = getToken();
        
        if (token) {
          // Tem token, pode renderizar
          setCanRender(true);
          setIsCheckingAuth(false);
        } else {
          // Não tem token, redirecionar para login
          setCanRender(false);
          setIsCheckingAuth(false);
          router.replace("/login");
        }
      } catch (error) {
        console.error("Erro ao verificar autenticação:", error);
        setCanRender(false);
        setIsCheckingAuth(false);
        router.replace("/login");
      }
    }, 100);

    return () => clearTimeout(timer);
  }, [router]);

  // Retorna null enquanto verifica - evita flicker
  if (isCheckingAuth) {
    return null;
  }

  if (!canRender) {
    return null;
  }

  return <>{children}</>;
}
