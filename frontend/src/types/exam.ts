export interface ExamUploadResponse {
  id: string;
  title: string;
  status: string;
  class_id: string;
  file_type: string;
  uploaded_at: string;
  task_id: string | null;
}

export interface ExamListItem {
  id: string;
  title: string;
  class_name: string;
  subject: string;
  status: string;
  uploaded_at: string;
  processed_at: string | null;
}

export interface ExamListResponse {
  items: ExamListItem[];
  total: number;
  page: number;
  per_page: number;
}

export interface ExamStatusResponse {
  exam_id: string;
  status: string;
  progress: number;
  message: string;
}
