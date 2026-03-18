export const SUBJECT_OPTIONS = [
  { value: "portugues", label: "Portugues" },
  { value: "matematica", label: "Matematica" },
  { value: "ingles", label: "Ingles" },
  { value: "ciencias", label: "Ciencias" },
  { value: "educacao_fisica", label: "Educacao Fisica" },
  { value: "historia", label: "Historia" },
  { value: "geografia", label: "Geografia" },
  { value: "filosofia", label: "Filosofia" },
  { value: "sociologia", label: "Sociologia" },
  { value: "artes", label: "Artes" },
] as const;

export type SubjectValue = (typeof SUBJECT_OPTIONS)[number]["value"];

const SUBJECT_LABEL_MAP: Record<string, string> = SUBJECT_OPTIONS.reduce<Record<string, string>>(
  (acc, item) => {
    acc[item.value] = item.label;
    return acc;
  },
  {}
);

export function subjectLabel(subject: string | null | undefined): string {
  if (!subject) {
    return "Nao definida";
  }
  return SUBJECT_LABEL_MAP[subject] ?? subject;
}
