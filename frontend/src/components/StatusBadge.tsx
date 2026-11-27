import type { DocumentStatus, SectionStatus } from "../types";

const LABELS: Record<string, string> = {
  CREATED: "Creado",
  UPLOADED: "Cargado",
  ANALYZING: "Analizando",
  IN_PROGRESS: "En progreso",
  PENDING_REVIEW: "Pendiente de revisión",
  APPROVED: "Aprobado",
  COMPLETED: "Completado",
  ERROR: "Error",
  PENDING: "Pendiente",
  ANSWERING: "Respondiendo",
  GENERATED: "Generado",
  REJECTED: "Rechazado",
};

const CLASS_MAP: Record<string, string> = {
  CREATED: "dm-badge-pending",
  UPLOADED: "dm-badge-progress",
  ANALYZING: "dm-badge-progress",
  IN_PROGRESS: "dm-badge-progress",
  ANSWERING: "dm-badge-progress",
  PENDING_REVIEW: "dm-badge-review",
  GENERATED: "dm-badge-review",
  APPROVED: "dm-badge-approved",
  COMPLETED: "dm-badge-approved",
  ERROR: "dm-badge-error",
  REJECTED: "dm-badge-error",
  PENDING: "dm-badge-pending",
};

export function StatusBadge({ status }: { status: DocumentStatus | SectionStatus }) {
  return <span className={`dm-badge ${CLASS_MAP[status] ?? "dm-badge-pending"}`}>{LABELS[status] ?? status}</span>;
}
