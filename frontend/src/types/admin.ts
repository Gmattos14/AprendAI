export interface AdminUserItem {
  id: string;
  email: string;
  full_name: string;
  designated_subject: string | null;
  role: "professor" | "coordenador";
  is_active: boolean;
  created_at: string;
}

export interface AdminUserListResponse {
  items: AdminUserItem[];
  total: number;
}

export interface AdminActivityItem {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  actor_user_id: string | null;
  actor_name: string;
  actor_email: string | null;
  actor_subject: string | null;
  details: Record<string, unknown>;
  created_at: string;
}

export interface AdminActivityListResponse {
  items: AdminActivityItem[];
  total: number;
}

export interface AdminCalendarItem {
  exam_id: string;
  title: string;
  subject: string;
  class_name: string;
  teacher_name: string;
  teacher_subject: string | null;
  scheduled_at: string;
  status: string;
}

export interface AdminCalendarResponse {
  items: AdminCalendarItem[];
  total: number;
}
