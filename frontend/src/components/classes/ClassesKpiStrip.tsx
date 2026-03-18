interface ClassesKpiStripProps {
  totalClasses: number;
  totalStudents: number;
  uniqueSubjects: number;
}

export function ClassesKpiStrip({
  totalClasses,
  totalStudents,
  uniqueSubjects,
}: ClassesKpiStripProps) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 mb-6">
      <KpiCard
        title="Total de Turmas"
        value={totalClasses}
        helper="Quantidade ativa no recorte atual"
        accent="bg-blue-50 text-blue-700"
      />
      <KpiCard
        title="Total de Alunos"
        value={totalStudents}
        helper="Soma de estudantes nas turmas"
        accent="bg-emerald-50 text-emerald-700"
      />
      <KpiCard
        title="Matérias"
        value={uniqueSubjects}
        helper="Disciplinas distintas cadastradas"
        accent="bg-amber-50 text-amber-700"
      />
    </div>
  );
}

function KpiCard({
  title,
  value,
  helper,
  accent,
}: {
  title: string;
  value: number;
  helper: string;
  accent: string;
}) {
  return (
    <article className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <p className="text-sm text-gray-500">{title}</p>
      <p className={`mt-2 inline-flex rounded-md px-2 py-1 text-3xl font-bold ${accent}`}>{value}</p>
      <p className="mt-3 text-xs text-gray-500">{helper}</p>
    </article>
  );
}
