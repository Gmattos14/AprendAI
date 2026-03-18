"use client";

import { categoryLabel } from "@/lib/utils";

interface Props {
  student_name: string;
  score: number | null;
  main_error_category: string | null;
  error_count: number;
  onClick?: () => void;
}

export function StudentCard({
  student_name,
  score,
  main_error_category,
  error_count,
  onClick,
}: Props) {
  return (
    <div
      className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow cursor-pointer"
      onClick={onClick}
    >
      <h3 className="font-medium text-gray-900">{student_name}</h3>
      <div className="mt-2 flex items-center gap-4 text-sm text-gray-600">
        {score !== null && (
          <span>
            Nota: <span className="font-semibold">{score}</span>
          </span>
        )}
        {main_error_category && (
          <span className="bg-red-100 text-red-700 px-2 py-0.5 rounded text-xs">
            {categoryLabel(main_error_category)}
          </span>
        )}
        <span>{error_count} erro(s)</span>
      </div>
    </div>
  );
}
