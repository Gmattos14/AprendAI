import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "EducAI - Assistente Educacional Inteligente",
  description: "Plataforma de IA para análise de provas e geração de relatórios cognitivos",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR">
      <body className="min-h-screen bg-gray-50">{children}</body>
    </html>
  );
}
