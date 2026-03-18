export interface StudentInfo {
  id: string;
  full_name: string;
  class_name: string;
}

export interface StudentSummary {
  student_id: string;
  student_name: string;
  score: number | null;
  main_error_category: string | null;
  error_count: number;
}

export interface ClassItem {
  id: string;
  name: string;
  subject: string;
  student_count: number;
}

export interface ClassListResponse {
  items: ClassItem[];
  total: number;
}
