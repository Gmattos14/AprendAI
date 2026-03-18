"use client";

import { categoryLabel } from "@/lib/utils";
import type { ReinforcementTaskItem } from "@/types/report";

interface Props {
  tasks: ReinforcementTaskItem[];
}

export function ReinforcementTaskList({ tasks }: Props) {
  if (tasks.length === 0) {
    return <p className="text-gray-500">Nenhuma tarefa de reforço disponível.</p>;
  }

  return (
    <div className="space-y-4">
      {tasks.map((task) => (
        <div key={task.id} className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h4 className="font-medium text-blue-800 mb-2">
            Reforço: {categoryLabel(task.target_category)}
          </h4>
          <ol className="list-decimal list-inside space-y-3">
            {task.exercises.map((ex, i) => (
              <li key={i} className="text-gray-800">
                <span className="font-medium">{ex.enunciado}</span>
                {ex.dica && (
                  <p className="text-sm text-gray-500 ml-5 mt-1">
                    Dica: {ex.dica}
                  </p>
                )}
                {ex.tipo && (
                  <span className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded ml-2">
                    {ex.tipo}
                  </span>
                )}
              </li>
            ))}
          </ol>
        </div>
      ))}
    </div>
  );
}
