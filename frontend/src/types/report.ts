export interface ErrorDistribution {
  conceitual: number;
  calculo_operacional: number;
  interpretacao_leitura: number;
  desatencao: number;
  correto: number;
}

export interface ExamReportResponse {
  exam: {
    id: string;
    title: string;
    class_name: string;
    subject: string;
    total_students: number;
    average_score: number | null;
  };
  error_distribution: ErrorDistribution;
  students_summary: {
    student_id: string;
    student_name: string;
    score: number | null;
    main_error_category: string | null;
    error_count: number;
  }[];
}

export interface CognitiveMap {
  strengths: string[];
  weaknesses: string[];
  error_history: {
    exam_title: string;
    date: string;
    category: string;
    explanation: string;
  }[];
}

export interface ReinforcementTaskItem {
  id: string;
  target_category: string;
  exercises: {
    enunciado: string;
    dica: string;
    tipo: string;
  }[];
}

export interface StudentReportResponse {
  student: {
    id: string;
    full_name: string;
    class_name: string;
  };
  cognitive_map: CognitiveMap;
  reinforcement_tasks: ReinforcementTaskItem[];
}

export interface ClassReportResponse {
  class_info: {
    id: string;
    name: string;
    subject: string;
    student_count: number;
  };
  aggregated_report: {
    pontos_fortes: string;
    pontos_fracos: string;
    sugestoes_reforco: string;
    destaques_alunos: string[];
  };
  error_distribution: ErrorDistribution;
  performance_over_time: {
    exam_title: string;
    date: string;
    avg_score: number | null;
  }[];
}
