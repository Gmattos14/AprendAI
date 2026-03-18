"use client";

import useSWR from "swr";
import api from "@/lib/api";
import type { ExamReportResponse, StudentReportResponse, ClassReportResponse } from "@/types/report";

const fetcher = (url: string) => api.get(url).then((res) => res.data);

export function useExamReport(examId: string | null) {
  const { data, error, isLoading } = useSWR<ExamReportResponse>(
    examId ? `/reports/exam/${examId}` : null,
    fetcher
  );
  return { report: data, isLoading, error };
}

export function useStudentReport(studentId: string | null, examId?: string) {
  const params = examId ? `?exam_id=${examId}` : "";
  const { data, error, isLoading } = useSWR<StudentReportResponse>(
    studentId ? `/reports/student/${studentId}${params}` : null,
    fetcher
  );
  return { report: data, isLoading, error };
}

export function useClassReport(classId: string | null) {
  const { data, error, isLoading } = useSWR<ClassReportResponse>(
    classId ? `/reports/class/${classId}` : null,
    fetcher
  );
  return { report: data, isLoading, error };
}
