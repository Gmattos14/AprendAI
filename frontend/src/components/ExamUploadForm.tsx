"use client";

import React, { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import api from "@/lib/api";
import { getApiErrorMessage } from "@/lib/errors";
import type { ExamUploadResponse } from "@/types/exam";
import type { ClassItem } from "@/types/student";

interface Props {
  classes: ClassItem[];
  onSuccess: (exam: ExamUploadResponse) => void;
}

export function ExamUploadForm({ classes, onSuccess }: Props) {
  const [title, setTitle] = useState("");
  const [subject, setSubject] = useState("");
  const [classId, setClassId] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      setFile(acceptedFiles[0]);
      setError(null);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "image/png": [".png"],
      "image/jpeg": [".jpg", ".jpeg"],
      "text/csv": [".csv"],
    },
    maxSize: 10 * 1024 * 1024, // 10MB
    maxFiles: 1,
  });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !title || !classId || !subject) {
      setError("Preencha todos os campos e selecione um arquivo");
      return;
    }

    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title);
    formData.append("class_id", classId);
    formData.append("subject", subject);

    try {
      const res = await api.post<ExamUploadResponse>("/exams/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      onSuccess(res.data);
      setTitle("");
      setSubject("");
      setClassId("");
      setFile(null);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Erro ao enviar prova"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Input
        label="Título da Prova"
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        placeholder="Ex: Prova Bimestral Matemática"
        required
      />

      <Input
        label="Matéria"
        value={subject}
        onChange={(e) => setSubject(e.target.value)}
        placeholder="Ex: Matemática"
        required
      />

      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-1">Turma</label>
        <select
          value={classId}
          onChange={(e) => setClassId(e.target.value)}
          className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary-500"
          required
        >
          <option value="">Selecione a turma</option>
          {classes.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} — {c.subject}
            </option>
          ))}
        </select>
      </div>

      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition-colors ${
          isDragActive
            ? "border-primary-500 bg-primary-50"
            : "border-gray-300 hover:border-gray-400"
        }`}
      >
        <input {...getInputProps()} />
        {file ? (
          <p className="text-primary-700 font-medium">{file.name}</p>
        ) : isDragActive ? (
          <p className="text-primary-600">Solte o arquivo aqui...</p>
        ) : (
          <div>
            <p className="text-gray-600">
              Arraste um arquivo ou clique para selecionar
            </p>
            <p className="text-sm text-gray-400 mt-1">PDF, PNG, JPG ou CSV (máx. 10MB)</p>
          </div>
        )}
      </div>

      {error && <p className="text-red-600 text-sm">{error}</p>}

      <Button type="submit" loading={loading} className="w-full">
        Enviar Prova
      </Button>
    </form>
  );
}
