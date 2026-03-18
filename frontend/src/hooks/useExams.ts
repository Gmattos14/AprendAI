"use client";

import useSWR from "swr";
import api from "@/lib/api";
import type { ExamListResponse, ExamStatusResponse } from "@/types/exam";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

export function useExams(classId?: string, status?: string) {
  const params = new URLSearchParams();
  if (classId) params.set("class_id", classId);
  if (status) params.set("status", status);

  const queryString = params.toString();
  const key = `/exams${queryString ? `?${queryString}` : ""}`;

  const { data, error, mutate, isLoading } = useSWR<ExamListResponse>(key, fetcher, {
    refreshInterval: 5000,
  });

  return {
    exams: data?.items || [],
    total: data?.total || 0,
    isLoading,
    error,
    mutate,
  };
}

export function useExamStatus(examId: string | null) {
  const { data, error, isLoading } = useSWR<ExamStatusResponse>(
    examId ? `/exams/${examId}/status` : null,
    fetcher,
    { refreshInterval: 3000 }
  );

  return { status: data, isLoading, error };
}
