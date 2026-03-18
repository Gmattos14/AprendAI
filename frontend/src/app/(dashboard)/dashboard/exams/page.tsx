"use client";

import Link from "next/link";
import { useExams } from "@/hooks/useExams";
import { statusLabel, formatDate } from "@/lib/utils";

export default function ExamsPage() {
  const { exams, isLoading } = useExams();

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Provas</h1>
        <Link
          href="/dashboard/exams/upload"
          className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 font-medium"
        >
          Enviar Prova
        </Link>
      </div>

      {isLoading ? (
        <p className="text-gray-500">Carregando...</p>
      ) : !exams?.length ? (
        <div className="bg-white border border-gray-200 rounded-lg p-8 text-center">
          <p className="text-gray-500 mb-4">Nenhuma prova enviada.</p>
          <Link
            href="/dashboard/exams/upload"
            className="text-primary-600 hover:underline font-medium"
          >
            Enviar sua primeira prova
          </Link>
        </div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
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
                    <Link
                      href={`/dashboard/exams/${exam.id}`}
                      className="text-primary-600 hover:underline"
                    >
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
      )}
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    pending: "bg-gray-100 text-gray-700",
    processing: "bg-yellow-100 text-yellow-700",
    done: "bg-green-100 text-green-700",
    error: "bg-red-100 text-red-700",
  };
  return (
    <span
      className={`text-xs px-2 py-1 rounded-full font-medium ${
        colors[status] ?? "bg-gray-100 text-gray-700"
      }`}
    >
      {statusLabel(status)}
    </span>
  );
}
