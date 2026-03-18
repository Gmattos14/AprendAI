"use client";

import { useParams, useRouter } from "next/navigation";
import { useStudentReport } from "@/hooks/useReports";
import { CognitiveMapChart } from "@/components/charts/CognitiveMapChart";
import { ReinforcementTaskList } from "@/components/ReinforcementTaskList";

export default function StudentReportPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { report, isLoading, error } = useStudentReport(id);

  return (
    <div>
      <button onClick={() => router.back()} className="text-sm text-gray-500 hover:text-gray-700 mb-4">
        ← Voltar
      </button>

      {isLoading && <p className="text-gray-500">Carregando relatório...</p>}
      {error && <p className="text-red-600">Erro ao carregar relatório do aluno.</p>}

      {report && (
        <div>
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-gray-900">{report.student.full_name}</h1>
            <p className="text-gray-500">{report.student.class_name}</p>
          </div>

          {/* Cognitive map */}
          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Mapa Cognitivo</h2>
            <CognitiveMapChart cognitiveMap={report.cognitive_map} />
          </div>

          {/* Reinforcement tasks */}
          <div className="bg-white border border-gray-200 rounded-lg p-6">
            <h2 className="text-lg font-semibold mb-4">Exercícios de Reforço</h2>
            <ReinforcementTaskList tasks={report.reinforcement_tasks} />
          </div>
        </div>
      )}
    </div>
  );
}
