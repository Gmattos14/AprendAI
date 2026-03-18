"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useParams, usePathname, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import useSWR from "swr";
import { useExamReport } from "@/hooks/useReports";
import { useExamStatus } from "@/hooks/useExams";
import { ErrorDistributionChart } from "@/components/charts/ErrorDistributionChart";
import { StudentCard } from "@/components/StudentCard";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import api from "@/lib/api";
import { getApiErrorMessage } from "@/lib/errors";
import { statusLabel } from "@/lib/utils";
import type { RecordListResponse, RecordType } from "@/types/records";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

const recordTypeLabel: Record<RecordType, string> = {
  assignment: "Trabalho",
  announcement: "Anúncio",
  warning: "Aviso",
  complaint: "Reclamação",
  grade: "Nota",
};

export default function ExamDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const { status } = useExamStatus(id);
  const { report, isLoading, error } = useExamReport(id);
  const [recordTypeFilter, setRecordTypeFilter] = useState<"all" | RecordType>(() => {
    const value = searchParams.get("rt");
    if (value === "assignment" || value === "announcement" || value === "warning" || value === "complaint" || value === "grade") {
      return value;
    }
    return "all";
  });
  const [recordStudentFilter, setRecordStudentFilter] = useState(() => searchParams.get("rs") ?? "");
  const [recordSearch, setRecordSearch] = useState(() => searchParams.get("rq") ?? "");
  const [recordPage, setRecordPage] = useState(() => {
    const value = Number(searchParams.get("rp") ?? "1");
    return Number.isFinite(value) && value > 0 ? value : 1;
  });

  const recordsKey = useMemo(() => {
    const params = new URLSearchParams();
    params.set("page", String(recordPage));
    params.set("per_page", "10");
    if (recordTypeFilter !== "all") params.set("type", recordTypeFilter);
    if (recordStudentFilter) params.set("student_id", recordStudentFilter);
    if (recordSearch.trim()) params.set("q", recordSearch.trim());
    return `/exams/${id}/records?${params.toString()}`;
  }, [id, recordPage, recordTypeFilter, recordStudentFilter, recordSearch]);

  const { data: records, mutate: mutateRecords } = useSWR<RecordListResponse>(
    recordsKey,
    fetcher
  );

  const [scoreByStudent, setScoreByStudent] = useState<Record<string, string>>({});
  const [savingGradeId, setSavingGradeId] = useState<string | null>(null);
  const [recordType, setRecordType] = useState<RecordType>("assignment");
  const [recordTitle, setRecordTitle] = useState("");
  const [recordContent, setRecordContent] = useState("");
  const [recordStudentId, setRecordStudentId] = useState("");
  const [recordScore, setRecordScore] = useState("");
  const [recordDueDate, setRecordDueDate] = useState("");
  const [savingRecord, setSavingRecord] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const isProcessing = status?.status === "pending" || status?.status === "processing";
  const isDone = status?.status === "done";

  const students = useMemo(() => report?.students_summary ?? [], [report]);
  const averageScore = useMemo(() => {
    if (!report) return null;
    if (report.exam.average_score === null || report.exam.average_score === undefined) {
      return null;
    }
    const parsed = Number(report.exam.average_score);
    return Number.isFinite(parsed) ? parsed : null;
  }, [report]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (recordTypeFilter !== "all") params.set("rt", recordTypeFilter);
    if (recordStudentFilter) params.set("rs", recordStudentFilter);
    if (recordSearch.trim()) params.set("rq", recordSearch.trim());
    if (recordPage > 1) params.set("rp", String(recordPage));
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname);
  }, [pathname, recordTypeFilter, recordStudentFilter, recordSearch, recordPage, router]);

  const handleSaveGrade = async (studentId: string) => {
    const value = scoreByStudent[studentId];
    if (!value) return;

    setSavingGradeId(studentId);
    setLocalError(null);
    try {
      await api.post(`/exams/${id}/grades`, {
        student_id: studentId,
        score: Number(value),
      });
    } catch (err: unknown) {
      setLocalError(getApiErrorMessage(err, "Erro ao salvar nota"));
    } finally {
      setSavingGradeId(null);
    }
  };

  const handleCreateRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingRecord(true);
    setLocalError(null);
    try {
      await api.post(`/exams/${id}/records`, {
        type: recordType,
        title: recordTitle,
        content: recordContent || null,
        student_id: recordStudentId || null,
        score: recordScore ? Number(recordScore) : null,
        due_date: recordDueDate ? new Date(recordDueDate).toISOString() : null,
      });
      setRecordTitle("");
      setRecordContent("");
      setRecordStudentId("");
      setRecordScore("");
      setRecordDueDate("");
      setRecordPage(1);
      mutateRecords();
    } catch (err: unknown) {
      setLocalError(getApiErrorMessage(err, "Erro ao salvar registro"));
    } finally {
      setSavingRecord(false);
    }
  };

  return (
    <div>
      <button onClick={() => router.back()} className="text-sm text-gray-500 hover:text-gray-700 mb-4">
        ← Voltar
      </button>

      {/* Status banner */}
      {isProcessing && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 mb-6">
          <p className="text-yellow-800 font-medium">
            {statusLabel(status?.status ?? "pending")}
          </p>
          {status?.progress !== undefined && (
            <div className="mt-2 w-full bg-yellow-200 rounded-full h-2">
              <div
                className="bg-yellow-500 h-2 rounded-full transition-all"
                style={{ width: `${status.progress}%` }}
              />
            </div>
          )}
          {status?.message && (
            <p className="text-yellow-700 text-sm mt-1">{status.message}</p>
          )}
        </div>
      )}

      {status?.status === "error" && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
          <p className="text-red-800">Erro no processamento. Tente enviar a prova novamente.</p>
        </div>
      )}

      {isLoading && isDone && <p className="text-gray-500">Carregando relatório...</p>}

      {error && isDone && (
        <p className="text-red-600">Erro ao carregar relatório.</p>
      )}

      {localError && <p className="text-red-600 mb-4">{localError}</p>}

      {report && (
        <div>
          <div className="mb-6">
            <h1 className="text-2xl font-bold text-gray-900">{report.exam.title}</h1>
            <p className="text-gray-500">
              {report.exam.class_name} — {report.exam.subject} — {report.exam.total_students} aluno(s)
            </p>
            {averageScore !== null && (
              <p className="text-lg font-semibold text-primary-700 mt-2">
                Média: {averageScore.toFixed(1)}
              </p>
            )}
          </div>

          {/* Error distribution chart */}
          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Distribuição de Erros</h2>
            <ErrorDistributionChart distribution={report.error_distribution} />
          </div>

          {/* Students */}
          <div className="mb-6">
            <h2 className="text-lg font-semibold mb-4">Alunos</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {students.map((s) => (
                <Link key={s.student_id} href={`/dashboard/reports/student/${s.student_id}`}>
                  <StudentCard
                    student_name={s.student_name}
                    score={s.score}
                    main_error_category={s.main_error_category}
                    error_count={s.error_count}
                  />
                </Link>
              ))}
            </div>
          </div>

          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Lançar Notas</h2>
            <div className="space-y-3">
              {students.map((s) => (
                <div key={s.student_id} className="grid grid-cols-1 md:grid-cols-5 gap-3 items-center">
                  <p className="md:col-span-2 text-sm text-gray-800">{s.student_name}</p>
                  <Input
                    label="Nota"
                    type="number"
                    min={0}
                    max={10}
                    step={0.1}
                    value={scoreByStudent[s.student_id] ?? (s.score ?? "")}
                    onChange={(e) =>
                      setScoreByStudent((prev) => ({ ...prev, [s.student_id]: e.target.value }))
                    }
                    placeholder="0 a 10"
                  />
                  <Button
                    variant="secondary"
                    onClick={() => handleSaveGrade(s.student_id)}
                    loading={savingGradeId === s.student_id}
                  >
                    Salvar Nota
                  </Button>
                </div>
              ))}
            </div>
          </div>

          <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
            <h2 className="text-lg font-semibold mb-4">Registros da Prova</h2>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-4">
              <div>
                <label className="text-sm text-gray-600">Filtrar tipo</label>
                <select
                  value={recordTypeFilter}
                  onChange={(e) => {
                    setRecordTypeFilter(e.target.value as "all" | RecordType);
                    setRecordPage(1);
                  }}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  <option value="all">Todos</option>
                  <option value="assignment">Trabalho</option>
                  <option value="announcement">Anúncio</option>
                  <option value="warning">Aviso</option>
                  <option value="complaint">Reclamação</option>
                  <option value="grade">Nota</option>
                </select>
              </div>
              <div>
                <label className="text-sm text-gray-600">Filtrar aluno</label>
                <select
                  value={recordStudentFilter}
                  onChange={(e) => {
                    setRecordStudentFilter(e.target.value);
                    setRecordPage(1);
                  }}
                  className="w-full border border-gray-300 rounded-lg px-3 py-2"
                >
                  <option value="">Todos</option>
                  {students.map((s) => (
                    <option key={s.student_id} value={s.student_id}>
                      {s.student_name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <Input
                  label="Buscar"
                  value={recordSearch}
                  onChange={(e) => {
                    setRecordSearch(e.target.value);
                    setRecordPage(1);
                  }}
                  placeholder="Titulo ou descricao"
                />
              </div>
              <div className="md:col-span-3 flex items-end text-sm text-gray-500">
                Total: {records?.total ?? 0}
              </div>
            </div>

            <form onSubmit={handleCreateRecord} className="space-y-3 mb-5">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                  <label className="text-sm text-gray-600">Tipo</label>
                  <select
                    value={recordType}
                    onChange={(e) => setRecordType(e.target.value as RecordType)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  >
                    <option value="assignment">Trabalho</option>
                    <option value="announcement">Anúncio</option>
                    <option value="warning">Aviso</option>
                    <option value="complaint">Reclamação</option>
                    <option value="grade">Nota</option>
                  </select>
                </div>
                <div>
                  <label className="text-sm text-gray-600">Aluno (opcional)</label>
                  <select
                    value={recordStudentId}
                    onChange={(e) => setRecordStudentId(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2"
                  >
                    <option value="">Sem aluno específico</option>
                    {students.map((s) => (
                      <option key={s.student_id} value={s.student_id}>
                        {s.student_name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <Input
                label="Titulo"
                value={recordTitle}
                onChange={(e) => setRecordTitle(e.target.value)}
                placeholder="Título do registro"
                required
              />
              <textarea
                value={recordContent}
                onChange={(e) => setRecordContent(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2"
                rows={3}
                placeholder="Descrição"
              />

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <Input
                  label="Nota"
                  type="number"
                  min={0}
                  max={10}
                  step={0.1}
                  value={recordScore}
                  onChange={(e) => setRecordScore(e.target.value)}
                  placeholder="Nota (opcional)"
                />
                <Input
                  label="Prazo"
                  type="datetime-local"
                  value={recordDueDate}
                  onChange={(e) => setRecordDueDate(e.target.value)}
                />
              </div>

              <Button type="submit" loading={savingRecord}>
                Adicionar Registro
              </Button>
            </form>

            {!records?.items.length ? (
              <p className="text-gray-500 text-sm">Nenhum registro adicionado.</p>
            ) : (
              <div className="space-y-3">
                {records.items.map((item) => (
                  <div key={item.id} className="border border-gray-200 rounded-lg p-3">
                    <p className="text-xs text-gray-500">{recordTypeLabel[item.type]}</p>
                    <p className="font-medium text-gray-900">{item.title}</p>
                    {item.student_name && (
                      <p className="text-sm text-gray-600">Aluno: {item.student_name}</p>
                    )}
                    {item.score !== null && (
                      <p className="text-sm text-gray-600">Nota: {item.score}</p>
                    )}
                    {item.content && <p className="text-sm text-gray-700 mt-1">{item.content}</p>}
                  </div>
                ))}
              </div>
            )}

            <div className="flex items-center justify-end gap-2 mt-4">
              <Button
                variant="secondary"
                onClick={() => setRecordPage((p) => Math.max(1, p - 1))}
                disabled={(records?.page ?? 1) <= 1}
              >
                Anterior
              </Button>
              <p className="text-sm text-gray-600">
                Página {records?.page ?? 1}
              </p>
              <Button
                variant="secondary"
                onClick={() => setRecordPage((p) => p + 1)}
                disabled={
                  (records?.page ?? 1) * (records?.per_page ?? 10) >= (records?.total ?? 0)
                }
              >
                Próxima
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
