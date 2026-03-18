"use client";

import { categoryLabel } from "@/lib/utils";
import type { CognitiveMap } from "@/types/report";

interface Props {
  cognitiveMap: CognitiveMap;
}

export function CognitiveMapChart({ cognitiveMap }: Props) {
  return (
    <div className="space-y-4">
      {/* Strengths */}
      <div className="bg-green-50 border border-green-200 rounded-lg p-4">
        <h4 className="font-medium text-green-800 mb-2">Pontos Fortes</h4>
        {cognitiveMap.strengths.length > 0 ? (
          <ul className="list-disc list-inside text-green-700">
            {cognitiveMap.strengths.map((s, i) => (
              <li key={i}>{categoryLabel(s)}</li>
            ))}
          </ul>
        ) : (
          <p className="text-green-600 text-sm">Sem dados suficientes</p>
        )}
      </div>

      {/* Weaknesses */}
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <h4 className="font-medium text-red-800 mb-2">Pontos Fracos</h4>
        {cognitiveMap.weaknesses.length > 0 ? (
          <ul className="list-disc list-inside text-red-700">
            {cognitiveMap.weaknesses.map((w, i) => (
              <li key={i}>{categoryLabel(w)}</li>
            ))}
          </ul>
        ) : (
          <p className="text-red-600 text-sm">Sem dificuldades detectadas</p>
        )}
      </div>

      {/* Error history */}
      {cognitiveMap.error_history.length > 0 && (
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
          <h4 className="font-medium text-gray-800 mb-2">Histórico de Erros</h4>
          <div className="space-y-2">
            {cognitiveMap.error_history.map((err, i) => (
              <div key={i} className="text-sm border-b border-gray-100 pb-2">
                <span className="font-medium">{err.exam_title}</span> — {err.date}
                <br />
                <span className="text-gray-600">
                  {categoryLabel(err.category)}: {err.explanation}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
