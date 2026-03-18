import { format, parseISO } from "date-fns";
import { ptBR } from "date-fns/locale";

export function formatDate(isoDate: string): string {
  return format(parseISO(isoDate), "dd/MM/yyyy", { locale: ptBR });
}

export function formatDateTime(isoDate: string): string {
  return format(parseISO(isoDate), "dd/MM/yyyy HH:mm", { locale: ptBR });
}

export function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    pending: "Pendente",
    processing: "Processando",
    completed: "Concluído",
    error: "Erro",
  };
  return labels[status] || status;
}

export function statusColor(status: string): string {
  const colors: Record<string, string> = {
    pending: "bg-yellow-100 text-yellow-800",
    processing: "bg-blue-100 text-blue-800",
    completed: "bg-green-100 text-green-800",
    error: "bg-red-100 text-red-800",
  };
  return colors[status] || "bg-gray-100 text-gray-800";
}

export function categoryLabel(category: string): string {
  const labels: Record<string, string> = {
    conceitual: "Conceitual",
    calculo_operacional: "Cálculo/Operacional",
    interpretacao_leitura: "Interpretação/Leitura",
    desatencao: "Desatenção",
    correto: "Correto",
  };
  return labels[category] || category;
}
