// Tipos (Model) — reflejan los esquemas Pydantic del backend.

export interface User {
  id: string;
  name: string;
  email: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export type DocumentStatus =
  | "CREATED"
  | "UPLOADED"
  | "ANALYZING"
  | "IN_PROGRESS"
  | "PENDING_REVIEW"
  | "APPROVED"
  | "COMPLETED"
  | "ERROR";

export type SectionStatus =
  | "PENDING"
  | "ANSWERING"
  | "GENERATED"
  | "PENDING_REVIEW"
  | "APPROVED"
  | "REJECTED";

export interface DocumentSummary {
  id: string;
  template_id: string;
  original_filename: string;
  status: DocumentStatus;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentSection {
  id: string;
  template_section_id: string;
  title: string;
  content: string;
  status: SectionStatus;
  regeneration_count: number;
  approved: boolean;
  required: boolean;
  order_index: number;
}

export interface Question {
  id: string;
  question: string;
  order_index: number;
  is_followup: boolean;
  answered: boolean;
}

export interface AnalyzeResult {
  document_id: string;
  status: DocumentStatus;
  total_sections: number;
  existing_sections: number;
  missing_required_sections: string[];
  pending_sections: string[];
}

export interface PreviewSection {
  title: string;
  order_index: number;
  content: string;
  status: SectionStatus;
  approved: boolean;
}

export interface Preview {
  document_id: string;
  status: DocumentStatus;
  sections: PreviewSection[];
}

export interface TemplateQuestionInfo {
  id: string;
  question_text: string;
  order_index: number;
  field_key: string | null;
}

export interface TemplateSectionInfo {
  id: string;
  title: string;
  order_index: number;
  required: boolean;
  heading_level: number;
  instructions: string;
  questions: TemplateQuestionInfo[];
}

export interface TemplateInfo {
  id: string;
  name: string;
  description: string;
  version: number;
  type: string;
  active: boolean;
  sections: TemplateSectionInfo[];
}

export interface ApiErrorBody {
  detail: string;
  code: string;
}
