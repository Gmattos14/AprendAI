"use client";

import React from "react";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Modal } from "@/components/ui/Modal";
import { ClassCard } from "@/components/classes/ClassCard";
import { ClassesGridSkeleton } from "@/components/classes/ClassesGridSkeleton";
import { ClassesKpiStrip } from "@/components/classes/ClassesKpiStrip";
import { ClassesTableView } from "@/components/classes/ClassesTableView";
import { useClassesPageState } from "@/hooks/useClassesPageState";

export default function ClassesPage() {
  const {
    createError,
    creating,
    currentPage,
    filteredClasses,
    handleCreate,
    isLoading,
    classesLoadError,
    mutate,
    name,
    openCreateModal,
    closeCreateModal,
    paginatedClasses,
    search,
    setCurrentPage,
    setName,
    setSearch,
    setSortBy,
    setSubject,
    setViewMode,
    showModal,
    sortBy,
    subject,
    totalStudents,
    totalPages,
    uniqueSubjects,
    viewMode,
  } = useClassesPageState();

  const renderContent = () => {
    if (isLoading) {
      return <ClassesGridSkeleton />;
    }

    if (filteredClasses.length === 0) {
      return (
        <div className="rounded-xl border border-dashed border-gray-300 bg-white p-10 text-center">
          <p className="text-lg font-medium text-gray-900">Nenhuma turma encontrada</p>
          <p className="mt-2 text-sm text-gray-500">
            Ajuste os filtros de busca ou crie sua primeira turma para começar.
          </p>
          <Button className="mt-5" onClick={openCreateModal}>
            Criar primeira turma
          </Button>
        </div>
      );
    }

    if (viewMode === "table") {
      return <ClassesTableView items={paginatedClasses} />;
    }

    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-6">
        {paginatedClasses.map((classItem) => (
          <ClassCard key={classItem.id} classItem={classItem} />
        ))}
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <section className="overflow-hidden rounded-2xl border border-blue-100 bg-gradient-to-r from-sky-50 via-blue-50 to-emerald-50 p-6">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Turmas</h1>
            <p className="mt-1 text-sm text-gray-600">
              Gerencie turmas, encontre disciplinas rapidamente e acompanhe volume de alunos.
            </p>
          </div>
          <Button onClick={openCreateModal} className="md:self-start">
            Nova Turma
          </Button>
        </div>
      </section>

      <ClassesKpiStrip totalClasses={filteredClasses.length} totalStudents={totalStudents} uniqueSubjects={uniqueSubjects} />

      <section className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
        <div className="grid grid-cols-1 gap-3 lg:grid-cols-[1fr_220px_220px]">
          <Input
            label="Buscar turma"
            placeholder="Digite nome da turma ou matéria"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />

          <div className="mb-4">
            <label htmlFor="sortBy" className="mb-1 block text-sm font-medium text-gray-700">
              Ordenar por
            </label>
            <select
              id="sortBy"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as "name-asc" | "name-desc" | "students-desc")}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="name-asc">Nome (A-Z)</option>
              <option value="name-desc">Nome (Z-A)</option>
              <option value="students-desc">Mais alunos</option>
            </select>
          </div>

          <div className="mb-4">
            <label htmlFor="viewMode" className="mb-1 block text-sm font-medium text-gray-700">
              Visualização
            </label>
            <select
              id="viewMode"
              value={viewMode}
              onChange={(e) => setViewMode(e.target.value as "grid" | "table")}
              className="w-full rounded-lg border border-gray-300 px-3 py-2 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-primary-500"
            >
              <option value="grid">Cards</option>
              <option value="table">Tabela</option>
            </select>
          </div>
        </div>
      </section>

      {classesLoadError && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          <div className="flex items-center justify-between gap-3">
            <p>{classesLoadError}</p>
            <Button variant="secondary" className="!py-1" onClick={() => mutate()}>
              Tentar novamente
            </Button>
          </div>
        </div>
      )}

      {renderContent()}

      {!isLoading && filteredClasses.length > 0 && (
        <div className="flex items-center justify-between gap-3 rounded-lg border border-gray-200 bg-white px-4 py-3">
          <p className="text-sm text-gray-600">
            Página {currentPage} de {totalPages}
          </p>
          <div className="flex gap-2">
            <Button
              variant="secondary"
              type="button"
              disabled={currentPage === 1}
              onClick={() => setCurrentPage((page) => Math.max(1, page - 1))}
            >
              Anterior
            </Button>
            <Button
              variant="secondary"
              type="button"
              disabled={currentPage === totalPages}
              onClick={() => setCurrentPage((page) => Math.min(totalPages, page + 1))}
            >
              Próxima
            </Button>
          </div>
        </div>
      )}

      <Modal isOpen={showModal} onClose={closeCreateModal} title="Nova Turma">
        <form onSubmit={handleCreate}>
          {createError && <p className="mb-3 text-sm text-red-600">{createError}</p>}
          <Input
            label="Nome da Turma"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Ex: 3º Ano B"
            required
          />
          <Input
            label="Matéria"
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="Ex: Matemática"
            required
          />
          <div className="mt-4 flex justify-end gap-2">
            <Button variant="secondary" type="button" onClick={closeCreateModal}>
              Cancelar
            </Button>
            <Button type="submit" loading={creating}>
              Criar
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
