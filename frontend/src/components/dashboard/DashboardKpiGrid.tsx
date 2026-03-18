interface Props {
  total: number;
  pending: number;
  processing: number;
  completed: number;
  completionRate: number;
}

export function DashboardKpiGrid({
  total,
  pending,
  processing,
  completed,
  completionRate,
}: Props) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
      <KpiCard
        label="Provas Enviadas"
        value={total}
        helper="Volume total no filtro atual"
        accent="bg-blue-50 text-blue-700"
      />
      <KpiCard
        label="Pendentes"
        value={pending}
        helper="Aguardando início de processamento"
        accent="bg-amber-50 text-amber-700"
      />
      <KpiCard
        label="Em Processamento"
        value={processing}
        helper="Execução ativa no pipeline"
        accent="bg-indigo-50 text-indigo-700"
      />
      <KpiCard
        label="Concluídas"
        value={completed}
        helper={`Taxa de conclusão: ${completionRate.toFixed(0)}%`}
        accent="bg-emerald-50 text-emerald-700"
      />
    </div>
  );
}

function KpiCard({
  label,
  value,
  helper,
  accent,
}: {
  label: string;
  value: number;
  helper: string;
  accent: string;
}) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5">
      <p className="text-sm text-gray-500 mb-2">{label}</p>
      <p className={`text-3xl font-bold inline-flex px-2 py-1 rounded-md ${accent}`}>{value}</p>
      <p className="text-xs text-gray-500 mt-3">{helper}</p>
    </div>
  );
}
