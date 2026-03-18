"use client";

import { useParams, useRouter } from "next/navigation";
import { useClassReport } from "@/hooks/useReports";
import { ErrorDistributionChart } from "@/components/charts/ErrorDistributionChart";
import { PerformanceOverTimeChart } from "@/components/charts/PerformanceOverTimeChart";

export default function ClassReportPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { report, isLoading, error } = useClassReport(id);

  return (
    <div>
      <button onClick={() => router.back()} className="text-sm text-gray-500 hover:text-gray-700 mb-4">
        ← Voltar
      </button>

      {isLoading && <p className="text-gray-500">Carregando relatório da turma...</p>}
      {error && <p className="text-red-600">Erro ao carregar relatório.</p>}

      {report && (
        <div>
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-gray-900">{report.class_info.name}</h1>
            <p className="text-gray-500">
              {report.class_info.subject} — {report.class_info.student_count} aluno(s)
            </p>
          </div>

          {/* Error distribution */}
          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Distribuição de Erros</h2>
            <ErrorDistributionChart distribution={report.error_distribution} />
          </div>

          {/* Performance over time */}
          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Desempenho ao Longo do Tempo</h2>
            <PerformanceOverTimeChart data={report.performance_over_time} />
          </div>

          {/* Aggregated report */}
          {report.aggregated_report && (
            <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6 space-y-4">
              <h2 className="text-lg font-semibold">Relatório Consolidado</h2>

              <div className="bg-green-50 border border-green-200 rounded-lg p-4">
                <h3 className="font-medium text-green-800 mb-1">Pontos Fortes</h3>
                <p className="text-green-700 text-sm">{report.aggregated_report.pontos_fortes}</p>
              </div>

              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <h3 className="font-medium text-red-800 mb-1">Pontos Fracos</h3>
                <p className="text-red-700 text-sm">{report.aggregated_report.pontos_fracos}</p>
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                <h3 className="font-medium text-blue-800 mb-1">Sugestões de Reforço</h3>
                <p className="text-blue-700 text-sm">{report.aggregated_report.sugestoes_reforco}</p>
              </div>

              {report.aggregated_report.destaques_alunos?.length > 0 && (
                <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
                  <h3 className="font-medium text-purple-800 mb-1">Destaques</h3>
                  <ul className="list-disc list-inside text-purple-700 text-sm">
                    {report.aggregated_report.destaques_alunos.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
