"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ExamUploadForm } from "@/components/ExamUploadForm";
import api from "@/lib/api";
import type { ClassItem } from "@/types/student";
import type { ExamUploadResponse } from "@/types/exam";

export default function ExamUploadPage() {
  const router = useRouter();
  const [classes, setClasses] = useState<ClassItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get("/classes")
      .then((res) => setClasses(res.data.items))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const handleSuccess = (exam: ExamUploadResponse) => {
    router.push(`/dashboard/exams/${exam.id}`);
  };

  return (
    <div className="max-w-xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">Enviar Prova</h1>

      {loading ? (
        <p className="text-gray-500">Carregando turmas...</p>
      ) : classes.length === 0 ? (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 text-yellow-800">
          Você precisa criar uma turma antes de enviar provas.{" "}
          <a href="/dashboard/classes" className="text-primary-600 hover:underline">
            Criar turma
          </a>
        </div>
      ) : (
        <div className="bg-white border border-gray-200 rounded-xl p-6">
          <ExamUploadForm classes={classes} onSuccess={handleSuccess} />
        </div>
      )}
    </div>
  );
}
