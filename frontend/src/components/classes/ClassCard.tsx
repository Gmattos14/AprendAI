import Link from "next/link";
import type { ClassItem } from "@/types/student";

interface ClassCardProps {
  classItem: ClassItem;
}

export function ClassCard({ classItem }: ClassCardProps) {
  return (
    <Link
      href={`/dashboard/classes/${classItem.id}`}
      className="group relative overflow-hidden rounded-xl border border-gray-200 bg-white p-5 shadow-sm transition-all hover:-translate-y-0.5 hover:border-primary-200 hover:shadow-md"
    >
      <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-primary-500 via-blue-500 to-emerald-500" />

      <div className="mt-2 flex items-start justify-between gap-3">
        <h3 className="line-clamp-2 text-base font-semibold text-gray-900">{classItem.name}</h3>
        <span className="rounded-full bg-primary-50 px-2 py-1 text-xs font-medium text-primary-700">
          {classItem.subject}
        </span>
      </div>

      <div className="mt-4 flex items-center justify-between">
        <p className="text-sm text-gray-500">Alunos cadastrados</p>
        <p className="rounded-md bg-gray-100 px-2 py-1 text-sm font-semibold text-gray-700">
          {classItem.student_count}
        </p>
      </div>

      <p className="mt-4 text-sm font-medium text-primary-700 opacity-80 transition-opacity group-hover:opacity-100">
        Abrir detalhes da turma
      </p>
    </Link>
  );
}
