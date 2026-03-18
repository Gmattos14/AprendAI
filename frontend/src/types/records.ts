export type RecordType = "assignment" | "announcement" | "warning" | "complaint" | "grade";

export interface RecordItem {
  id: string;
  type: RecordType;
  title: string;
  content: string | null;
  student_id: string | null;
  student_name: string | null;
  score: number | null;
  due_date: string | null;
  created_at: string;
}

export interface RecordListResponse {
  items: RecordItem[];
  total: number;
  page: number;
  per_page: number;
}
