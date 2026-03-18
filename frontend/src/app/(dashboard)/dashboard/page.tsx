"use client";

import { useEffect, useMemo, useState } from "react";
import { useExams } from "@/hooks/useExams";
import { useClassReport } from "@/hooks/useReports";
import { ErrorDistributionChart } from "@/components/charts/ErrorDistributionChart";
import { PerformanceOverTimeChart } from "@/components/charts/PerformanceOverTimeChart";
import { DashboardFilters } from "@/components/dashboard/DashboardFilters";
import { DashboardKpiGrid } from "@/components/dashboard/DashboardKpiGrid";
import { DashboardAlerts, type DashboardAlertItem } from "@/components/dashboard/DashboardAlerts";
import { DashboardRecentExamsTable } from "@/components/dashboard/DashboardRecentExamsTable";
import type { ClassListResponse, ClassItem } from "@/types/student";
import useSWR from "swr";
import api from "@/lib/api";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

function statusApiValue(statusFilter: string): string | undefined {
  if (statusFilter === "all") return undefined;
  return statusFilter;
}

function isCompletedStatus(status: string): boolean {
  return status === "completed" || status === "done";
}

export default function DashboardPage() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const [selectedClassId, setSelectedClassId] = useState(searchParams.get("class") ?? "");
  const [statusFilter, setStatusFilter] = useState(searchParams.get("status") ?? "all");

  const { data: classesData } = useSWR<ClassListResponse>("/classes", fetcher);
  const classes = useMemo(() => classesData?.items ?? [], [classesData?.items]);

  const { exams, isLoading, total } = useExams(selectedClassId || undefined, statusApiValue(statusFilter));
  const { report: classReport, isLoading: classReportLoading } = useClassReport(selectedClassId || null);

  useEffect(() => {
    if (!selectedClassId && classes.length > 0) {
      setSelectedClassId(classes[0].id);
    }
  }, [selectedClassId, classes]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (selectedClassId) params.set("class", selectedClassId);
    if (statusFilter !== "all") params.set("status", statusFilter);
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname);
  }, [pathname, router, selectedClassId, statusFilter]);

  const sortedExams = useMemo(
    () => [...exams].sort((a, b) => new Date(b.uploaded_at).getTime() - new Date(a.uploaded_at).getTime()),
    [exams]
  );

  const recent = sortedExams.slice(0, 6);

  const counters = useMemo(() => {
    const pending = exams.filter((e) => e.status === "pending").length;
    const processing = exams.filter((e) => e.status === "processing").length;
    const error = exams.filter((e) => e.status === "error").length;
    const completed = exams.filter((e) => isCompletedStatus(e.status)).length;
    const completionRate = total > 0 ? (completed / total) * 100 : 0;

    return { pending, processing, error, completed, completionRate };
  }, [exams, total]);

  const selectedClass = useMemo(
    () => classes.find((c) => c.id === selectedClassId) ?? null,
    [classes, selectedClassId]
  );

  const alerts = useMemo<DashboardAlertItem[]>(() => {
    const items: DashboardAlertItem[] = [];

    if (counters.error > 0) {
      items.push({
        id: "errors",
        title: `${counters.error} prova(s) com falha de processamento`,
        description: "Revisar provas com erro evita lacunas na análise pedagógica.",
        ctaLabel: "Abrir lista de provas",
        href: "/dashboard/exams",
        tone: "critical",
      });
    }

    if (counters.processing > 0) {
      items.push({
        id: "processing",
        title: `${counters.processing} prova(s) em processamento`,
        description: "Acompanhe progresso para evitar atraso no retorno aos alunos.",
        ctaLabel: "Acompanhar status",
        href: "/dashboard/exams",
        tone: "attention",
      });
    }

    if (counters.pending > 0) {
      items.push({
        id: "pending",
        title: `${counters.pending} prova(s) pendente(s)`,
        description: "Priorize o envio para manter a cadência de avaliações.",
        ctaLabel: "Enviar nova prova",
        href: "/dashboard/exams/upload",
        tone: "info",
      });
    }

    return items.slice(0, 3);
  }, [counters.error, counters.pending, counters.processing]);

  return (
    <div className="space-y-6">
      <section className="bg-gradient-to-r from-slate-900 to-slate-800 rounded-2xl p-6 text-white">
        <p className="text-xs uppercase tracking-[0.18em] text-slate-300">Painel Pedagógico</p>
        <div className="mt-2 flex flex-col md:flex-row md:items-end md:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold">Visão de Aprendizagem</h1>
            <p className="text-slate-300 mt-1 text-sm">
              {selectedClass
                ? `Indicadores e tendências de ${selectedClass.name}`
                : "Acompanhe indicadores, tendências e prioridades da escola."}
            </p>
          </div>
          <div className="flex gap-2">
            <Link href="/dashboard/exams/upload" className="px-4 py-2 rounded-lg bg-white text-slate-900 font-medium text-sm hover:bg-slate-100">
              Enviar Prova
            </Link>
            <Link href="/dashboard/exams" className="px-4 py-2 rounded-lg border border-slate-500 text-white font-medium text-sm hover:bg-slate-700">
              Ver Provas
            </Link>
          </div>
        </div>
      </section>

      <DashboardFilters
        classes={classes as ClassItem[]}
        selectedClassId={selectedClassId}
        statusFilter={statusFilter}
        onClassChange={setSelectedClassId}
        onStatusChange={setStatusFilter}
      />

      <DashboardKpiGrid
        total={total}
        pending={counters.pending}
        processing={counters.processing}
        completed={counters.completed}
        completionRate={counters.completionRate}
      />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-lg font-semibold text-gray-900 mb-1">Tendência de Desempenho</h2>
          <p className="text-sm text-gray-500 mb-4">Média por prova ao longo do tempo para a turma selecionada.</p>
          {selectedClassId && classReport ? (
            <PerformanceOverTimeChart data={classReport.performance_over_time} />
          ) : (
            <p className="text-sm text-gray-500 py-8 text-center">
              {classReportLoading ? "Carregando tendência..." : "Selecione uma turma para visualizar a tendência."}
            </p>
          )}
        </div>
        <DashboardAlerts alerts={alerts} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
        <div className="xl:col-span-2 bg-white border border-gray-200 rounded-xl p-5">
          <h2 className="text-lg font-semibold text-gray-900 mb-1">Distribuição de Erros</h2>
          <p className="text-sm text-gray-500 mb-4">Categorias que mais impactam a turma no período atual.</p>
          {selectedClassId && classReport ? (
            <ErrorDistributionChart distribution={classReport.error_distribution} />
          ) : (
            <p className="text-sm text-gray-500 py-8 text-center">
              {classReportLoading ? "Carregando distribuição..." : "Selecione uma turma para visualizar a distribuição."}
            </p>
          )}
        </div>

        <div className="xl:col-span-3">
          <div className="mb-3">
            <h2 className="text-lg font-semibold text-gray-900">Provas Recentes</h2>
            <p className="text-sm text-gray-500">Últimas avaliações no contexto dos filtros aplicados.</p>
          </div>
          <DashboardRecentExamsTable exams={recent} isLoading={isLoading} />
        </div>
      </div>
    </div>
  );
}
