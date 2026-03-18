"use client";

import type { ClassItem } from "@/types/student";

interface Props {
  classes: ClassItem[];
  selectedClassId: string;
  statusFilter: string;
  onClassChange: (value: string) => void;
  onStatusChange: (value: string) => void;
}

export function DashboardFilters({
  classes,
  selectedClassId,
  statusFilter,
  onClassChange,
  onStatusChange,
}: Props) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 mb-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Turma</label>
          <select
            value={selectedClassId}
            onChange={(e) => onClassChange(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2"
          >
            <option value="">Todas as turmas</option>
            {classes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Status</label>
          <select
            value={statusFilter}
            onChange={(e) => onStatusChange(e.target.value)}
            className="w-full border border-gray-300 rounded-lg px-3 py-2"
          >
            <option value="all">Todos</option>
            <option value="pending">Pendentes</option>
            <option value="processing">Em processamento</option>
            <option value="completed">Concluídas</option>
            <option value="error">Com erro</option>
          </select>
        </div>
      </div>
    </div>
  );
}
