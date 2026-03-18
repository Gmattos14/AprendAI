import Link from "next/link";
import { formatDate, statusLabel } from "@/lib/utils";
import type { ExamListItem } from "@/types/exam";

interface Props {
  exams: ExamListItem[];
  isLoading: boolean;
}

export function DashboardRecentExamsTable({ exams, isLoading }: Props) {
  if (isLoading) {
    return <p className="text-gray-500">Carregando provas recentes...</p>;
  }

  if (exams.length === 0) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-8 text-center">
        <p className="text-gray-500 mb-4">Nenhuma prova encontrada para os filtros atuais.</p>
        <Link href="/dashboard/exams/upload" className="text-primary-600 hover:underline font-medium">
          Enviar nova prova
        </Link>
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
      <table className="w-full text-sm">
        <thead className="bg-gray-50">
          <tr>
            <th className="text-left px-4 py-3 font-medium text-gray-600">Título</th>
            <th className="text-left px-4 py-3 font-medium text-gray-600">Turma</th>
            <th className="text-left px-4 py-3 font-medium text-gray-600">Matéria</th>
            <th className="text-left px-4 py-3 font-medium text-gray-600">Status</th>
            <th className="text-left px-4 py-3 font-medium text-gray-600">Data</th>
          </tr>
        </thead>
        <tbody>
          {exams.map((exam) => (
            <tr key={exam.id} className="border-t border-gray-100 hover:bg-gray-50">
              <td className="px-4 py-3">
                <Link href={`/dashboard/exams/${exam.id}`} className="text-primary-700 hover:underline font-medium">
                  {exam.title}
                </Link>
              </td>
              <td className="px-4 py-3 text-gray-600">{exam.class_name}</td>
              <td className="px-4 py-3 text-gray-600">{exam.subject}</td>
              <td className="px-4 py-3">
                <StatusBadge status={exam.status} />
              </td>
              <td className="px-4 py-3 text-gray-500">{formatDate(exam.uploaded_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    pending: "bg-amber-100 text-amber-800",
    processing: "bg-blue-100 text-blue-800",
    completed: "bg-emerald-100 text-emerald-800",
    done: "bg-emerald-100 text-emerald-800",
    error: "bg-red-100 text-red-800",
  };

  return (
    <span className={`text-xs px-2 py-1 rounded-full font-medium ${colors[status] ?? "bg-gray-100 text-gray-700"}`}>
      {statusLabel(status === "done" ? "completed" : status)}
    </span>
  );
}
