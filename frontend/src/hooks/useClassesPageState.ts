"use client";

import { useEffect, useMemo, useState } from "react";
import { useClasses, type ClassSortKey } from "@/hooks/useClasses";

const PAGE_SIZE = 9;

export type ClassesViewMode = "grid" | "table";

export function useClassesPageState() {
  const { classes, isLoading, error, mutate, createClass } = useClasses();
  const [showModal, setShowModal] = useState(false);
  const [name, setName] = useState("");
  const [subject, setSubject] = useState("");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState<ClassSortKey>("name-asc");
  const [viewMode, setViewMode] = useState<ClassesViewMode>("grid");
  const [currentPage, setCurrentPage] = useState(1);
  const [creating, setCreating] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const filteredClasses = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();
    const list = normalizedSearch
      ? classes.filter((item) => {
          return (
            item.name.toLowerCase().includes(normalizedSearch) ||
            item.subject.toLowerCase().includes(normalizedSearch)
          );
        })
      : classes;

    return [...list].sort((a, b) => {
      if (sortBy === "students-desc") {
        return b.student_count - a.student_count;
      }
      if (sortBy === "name-desc") {
        return b.name.localeCompare(a.name, "pt-BR");
      }
      return a.name.localeCompare(b.name, "pt-BR");
    });
  }, [classes, search, sortBy]);

  const totalStudents = useMemo(() => {
    return filteredClasses.reduce((acc, item) => acc + item.student_count, 0);
  }, [filteredClasses]);

  const uniqueSubjects = useMemo(() => {
    return new Set(filteredClasses.map((item) => item.subject.toLowerCase())).size;
  }, [filteredClasses]);

  const totalPages = Math.max(1, Math.ceil(filteredClasses.length / PAGE_SIZE));

  useEffect(() => {
    setCurrentPage(1);
  }, [search, sortBy]);

  useEffect(() => {
    if (currentPage > totalPages) {
      setCurrentPage(totalPages);
    }
  }, [currentPage, totalPages]);

  const paginatedClasses = useMemo(() => {
    const start = (currentPage - 1) * PAGE_SIZE;
    return filteredClasses.slice(start, start + PAGE_SIZE);
  }, [currentPage, filteredClasses]);

  const classesLoadError = error ? "Erro ao carregar turmas." : null;

  const openCreateModal = () => {
    setCreateError(null);
    setShowModal(true);
  };

  const closeCreateModal = () => {
    setShowModal(false);
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError(null);
    setCreating(true);
    try {
      await createClass({ name, subject });
      setShowModal(false);
      setName("");
      setSubject("");
    } catch {
      setCreateError("Nao foi possivel criar a turma. Tente novamente.");
    } finally {
      setCreating(false);
    }
  };

  return {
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
    search,
    setName,
    setCurrentPage,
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
    paginatedClasses,
  };
}
