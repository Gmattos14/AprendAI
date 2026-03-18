"use client";

import useSWR from "swr";
import api from "@/lib/api";
import type { ClassItem, ClassListResponse } from "@/types/student";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

export type ClassSortKey = "name-asc" | "name-desc" | "students-desc";

export function useClasses() {
  const { data, error, mutate, isLoading } = useSWR<ClassListResponse>("/classes", fetcher);

  const createClass = async (payload: Pick<ClassItem, "name" | "subject">) => {
    await api.post("/classes", payload);
    await mutate();
  };

  return {
    classes: data?.items || [],
    total: data?.total || 0,
    isLoading,
    error,
    mutate,
    createClass,
  };
}
