export interface SignupRequest {
  email: string;
  password: string;
  full_name: string;
  role: "professor" | "coordenador";
  designated_subject?: string | null;
  school_name: string;
}

export interface SignupResponse {
  id: string;
  email: string;
  full_name: string;
  designated_subject: string | null;
  role: string;
  school_id: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  designated_subject?: string | null;
  role: string;
  school_id: string;
}
