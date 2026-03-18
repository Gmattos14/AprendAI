import type { AdminActivityItem } from "@/types/admin";
import { subjectLabel } from "@/lib/subjects";

interface ActivityBadge {
  label: string;
  className: string;
}

function toStringValue(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value.trim() : null;
}

function toBooleanValue(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function toNumberValue(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function toEntityRef(value: unknown): string | null {
  const raw = toStringValue(value);
  if (!raw) {
    return null;
  }
  return shortRef(raw);
}

function shortRef(id: string | null): string {
  if (!id) {
    return "-";
  }
  return id.length > 8 ? id.slice(0, 8) : id;
}

function entityLabel(entityType: string): string {
  const labels: Record<string, string> = {
    user: "conta",
    class: "turma",
    exam: "avaliacao",
    class_record: "registro de turma",
    exam_record: "registro de avaliacao",
  };

  return labels[entityType] ?? entityType;
}

function joinParts(parts: Array<string | null>): string {
  return parts.filter((part): part is string => Boolean(part && part.trim())).join(" • ");
}

function accountFieldLabel(field: string): string {
  const labels: Record<string, string> = {
    full_name: "nome",
    email: "email",
    role: "perfil",
    designated_subject: "materia",
    password: "senha",
  };
  return labels[field] ?? field;
}

export function getActivityBadge(item: AdminActivityItem): ActivityBadge {
  switch (item.action) {
    case "ACCOUNT_CREATED":
    case "ACCOUNT_UPDATED":
    case "ACCOUNT_STATUS_UPDATED":
      return {
        label: "Conta",
        className: "bg-red-100 text-red-700",
      };
    case "CLASS_CREATED":
    case "STUDENTS_BATCH_CREATED":
      return {
        label: "Turma",
        className: "bg-blue-100 text-blue-700",
      };
    case "EXAM_UPLOADED":
      return {
        label: "Avaliacao",
        className: "bg-amber-100 text-amber-800",
      };
    case "EXAM_GRADE_UPDATED":
      return {
        label: "Nota",
        className: "bg-green-100 text-green-700",
      };
    case "CLASS_RECORD_CREATED":
    case "EXAM_RECORD_CREATED":
      return {
        label: "Registro",
        className: "bg-violet-100 text-violet-700",
      };
    default:
      return {
        label: "Acao",
        className: "bg-gray-100 text-gray-700",
      };
  }
}

export function formatActivityDescription(item: AdminActivityItem): string {
  const details = item.details ?? {};
  const email = toStringValue(details["email"]);
  const role = toStringValue(details["role"]);
  const created = toNumberValue(details["created"]);
  const title = toStringValue(details["title"]);
  const className = toStringValue(details["name"]);
  const subject = toStringValue(details["subject"]);
  const designatedSubject = toStringValue(details["designated_subject"]);
  const updatedFields = details["updated_fields"];
  const isActive = toBooleanValue(details["is_active"]);
  const score = toNumberValue(details["score"]);
  const classRef = toEntityRef(details["class_id"]);
  const studentRef = toEntityRef(details["student_id"]);
  const roleLabel = role === "coordenador" ? "coordenador" : "professor";

  switch (item.action) {
    case "ACCOUNT_CREATED": {
      return joinParts([
        `Conta de ${roleLabel} criada`,
        email ? `email ${email}` : null,
        roleLabel === "professor" && designatedSubject
          ? `materia ${subjectLabel(designatedSubject)}`
          : null,
      ]).concat(".");
    }
    case "ACCOUNT_STATUS_UPDATED": {
      const statusLabel = isActive === false ? "desativada" : "ativada";
      return joinParts([`Conta ${statusLabel}`, email ? `email ${email}` : null]).concat(".");
    }
    case "ACCOUNT_UPDATED": {
      const fields = Array.isArray(updatedFields)
        ? updatedFields.filter((field): field is string => typeof field === "string")
        : [];
      const fieldText =
        fields.length > 0
          ? `campos alterados ${fields.map((field) => accountFieldLabel(field)).join(", ")}`
          : null;
      return joinParts([
        "Dados da conta atualizados",
        email ? `email ${email}` : null,
        role ? `perfil ${role}` : null,
        role === "professor" && designatedSubject
          ? `materia ${subjectLabel(designatedSubject)}`
          : null,
        fieldText,
      ]).concat(".");
    }
    case "CLASS_CREATED": {
      return joinParts([
        "Turma criada",
        className ? `nome ${className}` : null,
        subject ? `materia ${subjectLabel(subject)}` : null,
      ]).concat(".");
    }
    case "STUDENTS_BATCH_CREATED": {
      const summary = created !== null ? `${created} aluno(s) cadastrados` : "Alunos cadastrados em lote";
      return joinParts([summary, classRef ? `turma ${classRef}` : null]).concat(".");
    }
    case "EXAM_UPLOADED": {
      return joinParts([
        "Avaliacao enviada",
        title ? `titulo ${title}` : null,
        subject ? `materia ${subjectLabel(subject)}` : null,
        classRef ? `turma ${classRef}` : null,
      ]).concat(".");
    }
    case "EXAM_GRADE_UPDATED": {
      return joinParts([
        score !== null ? `Nota atualizada para ${score}` : "Nota da avaliacao atualizada",
        studentRef ? `aluno ${studentRef}` : null,
      ]).concat(".");
    }
    case "CLASS_RECORD_CREATED": {
      return joinParts([
        "Registro de turma criado",
        title ? `titulo ${title}` : null,
        studentRef ? `aluno ${studentRef}` : null,
      ]).concat(".");
    }
    case "EXAM_RECORD_CREATED": {
      return joinParts([
        "Registro de avaliacao criado",
        title ? `titulo ${title}` : null,
        studentRef ? `aluno ${studentRef}` : null,
      ]).concat(".");
    }
    default: {
      const entity = entityLabel(item.entity_type);
      return `Acao ${item.action} em ${entity} (${shortRef(item.entity_id)}).`;
    }
  }
}

export function formatActivityReference(item: AdminActivityItem): string {
  const entity = entityLabel(item.entity_type);
  const reference = shortRef(item.entity_id);
  return `Referencia: ${entity} ${reference}`;
}
