"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useParams, usePathname, useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import useSWR from "swr";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import api from "@/lib/api";
import { getApiErrorMessage } from "@/lib/errors";
import type { ClassItem } from "@/types/student";
import type { RecordListResponse, RecordType } from "@/types/records";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

const recordTypeLabel: Record<RecordType, string> = {
  assignment: "Trabalho",
  announcement: "Anúncio",
  warning: "Aviso",
  complaint: "Reclamação",
  grade: "Nota",
};

interface ClassDetail extends ClassItem {
  students: { id: string; full_name: string }[];
}

export default function ClassDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const [classe, setClasse] = useState<ClassDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [showStudentModal, setShowStudentModal] = useState(false);
  const [studentNames, setStudentNames] = useState("");
  const [adding, setAdding] = useState(false);
  const [error, setError] = useState<string | null>(null);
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
    return `/classes/${id}/records?${params.toString()}`;
  }, [id, recordPage, recordTypeFilter, recordStudentFilter, recordSearch]);

  const { data: records, mutate: mutateRecords } = useSWR<RecordListResponse>(
    recordsKey,
    fetcher
  );

  const [recordType, setRecordType] = useState<RecordType>("assignment");
  const [recordTitle, setRecordTitle] = useState("");
  const [recordContent, setRecordContent] = useState("");
  const [recordStudentId, setRecordStudentId] = useState("");
  const [recordScore, setRecordScore] = useState("");
  const [recordDueDate, setRecordDueDate] = useState("");
  const [savingRecord, setSavingRecord] = useState(false);

  const fetchClass = async () => {
    setLoading(true);
    try {
      const res = await api.get(`/classes/${id}`);
      setClasse(res.data);
    } catch {
      setError("Turma não encontrada");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClass();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  useEffect(() => {
    const params = new URLSearchParams();
    if (recordTypeFilter !== "all") params.set("rt", recordTypeFilter);
    if (recordStudentFilter) params.set("rs", recordStudentFilter);
    if (recordSearch.trim()) params.set("rq", recordSearch.trim());
    if (recordPage > 1) params.set("rp", String(recordPage));
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname);
  }, [pathname, recordTypeFilter, recordStudentFilter, recordSearch, recordPage, router]);

  const handleAddStudents = async (e: React.FormEvent) => {
    e.preventDefault();
    const students = studentNames
      .split("\n")
      .map((name) => name.trim())
      .filter(Boolean)
      .map((full_name) => ({ full_name }));

    if (students.length === 0) return;

    setAdding(true);
    try {
      await api.post(`/classes/${id}/students`, { students });
      setShowStudentModal(false);
      setStudentNames("");
      fetchClass();
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Erro ao adicionar alunos"));
    } finally {
      setAdding(false);
    }
  };

  const handleCreateRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingRecord(true);
    try {
      await api.post(`/classes/${id}/records`, {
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
      setError(getApiErrorMessage(err, "Erro ao adicionar registro"));
    } finally {
      setSavingRecord(false);
    }
  };

  if (loading) return <p className="text-gray-500">Carregando...</p>;
  if (!classe) return <p className="text-red-600">{error || "Turma não encontrada"}</p>;

  return (
    <div>
      <button onClick={() => router.back()} className="text-sm text-gray-500 hover:text-gray-700 mb-4">
        ← Voltar
      </button>

      <div className="flex justify-between items-start mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{classe.name}</h1>
          <p className="text-gray-500">{classe.subject}</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => setShowStudentModal(true)}>
            Adicionar Alunos
          </Button>
          <Link href={`/dashboard/reports/class/${id}`}>
            <Button variant="secondary">Relatório da Turma</Button>
          </Link>
        </div>
      </div>

      {error && <p className="text-red-600 text-sm mb-4">{error}</p>}

      <h2 className="text-lg font-semibold mb-4">Alunos ({classe.students?.length ?? 0})</h2>

      {(!classe.students || classe.students.length === 0) ? (
        <p className="text-gray-500">Nenhum aluno cadastrado nesta turma.</p>
      ) : (
        <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Nome</th>
                <th className="text-left px-4 py-3 font-medium text-gray-600">Ações</th>
              </tr>
            </thead>
            <tbody>
              {classe.students.map((s) => (
                <tr key={s.id} className="border-t border-gray-100">
                  <td className="px-4 py-3 text-gray-900">{s.full_name}</td>
                  <td className="px-4 py-3">
                    <Link
                      href={`/dashboard/reports/student/${s.id}`}
                      className="text-primary-600 hover:underline text-sm"
                    >
                      Ver Relatório
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <div className="bg-white border border-gray-200 rounded-lg p-6 mt-6">
        <h2 className="text-lg font-semibold mb-4">Registros da Turma</h2>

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
              {classe.students?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.full_name}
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
                {classe.students?.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.full_name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <Input
            label="Titulo"
            value={recordTitle}
            onChange={(e) => setRecordTitle(e.target.value)}
            placeholder="Título"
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

          <Button type="submit" loading={savingRecord}>Adicionar Registro</Button>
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
          <p className="text-sm text-gray-600">Página {records?.page ?? 1}</p>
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

      <Modal
        isOpen={showStudentModal}
        onClose={() => setShowStudentModal(false)}
        title="Adicionar Alunos"
      >
        <form onSubmit={handleAddStudents}>
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-1">
              Nomes dos alunos (um por linha)
            </label>
            <textarea
              value={studentNames}
              onChange={(e) => setStudentNames(e.target.value)}
              rows={6}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
              placeholder="Ana Silva&#10;João Santos&#10;Maria Souza"
              required
            />
          </div>
          <div className="flex gap-2 justify-end">
            <Button variant="secondary" type="button" onClick={() => setShowStudentModal(false)}>
              Cancelar
            </Button>
            <Button type="submit" loading={adding}>
              Adicionar
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
