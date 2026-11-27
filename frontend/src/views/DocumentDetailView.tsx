import { Link, useParams } from "react-router-dom";
import { useDocumentDetailViewModel } from "../viewmodels/useDocumentDetailViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";
import { ProgressBar } from "../components/ProgressBar";
import type { DocumentSection } from "../types";

function sectionRoute(documentId: string, section: DocumentSection): string {
  const hasContent = section.status !== "PENDING" && section.status !== "ANSWERING";
  return hasContent
    ? `/documents/${documentId}/sections/${section.id}/review`
    : `/documents/${documentId}/sections/${section.id}/chat`;
}

// RF03/RF04 — progreso de secciones obligatorias/pendientes tras el
// análisis; RF17 (adaptado) — punto de entrada al historial del documento.
export function DocumentDetailView() {
  const { documentId } = useParams<{ documentId: string }>();
  const {
    document,
    sections,
    loading,
    analyzing,
    error,
    analyze,
    progressPercent,
    allRequiredApproved,
  } = useDocumentDetailViewModel(documentId);

  if (loading) {
    return (
      <div className="dm-container">
        <Spinner dark />
      </div>
    );
  }

  if (!document) {
    return (
      <div className="dm-container">
        <Alert type="error">{error ?? "Documento no encontrado."}</Alert>
      </div>
    );
  }

  return (
    <div className="dm-container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h1 style={{ marginBottom: 4 }}>{document.original_filename}</h1>
          <StatusBadge status={document.status} />
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <Link to={`/documents/${document.id}/preview`} className="dm-btn dm-btn-outline">
            Vista previa
          </Link>
          <Link to={`/documents/${document.id}/download`} className="dm-btn dm-btn-accent">
            Descargar
          </Link>
        </div>
      </div>

      {error && <Alert type="error">{error}</Alert>}
      {document.error_message && <Alert type="error">{document.error_message}</Alert>}

      {document.status === "UPLOADED" && (
        <div className="dm-card" style={{ marginTop: 16 }}>
          <p>Tu documento se cargó correctamente. Analiza su estructura para identificar las secciones pendientes.</p>
          <button className="dm-btn dm-btn-primary" onClick={analyze} disabled={analyzing}>
            {analyzing ? <Spinner /> : "Analizar plantilla"}
          </button>
        </div>
      )}

      {sections.length > 0 && (
        <>
          <div style={{ margin: "20px 0" }}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 6 }}>
              <span>Progreso de secciones obligatorias</span>
              <span>{progressPercent}%</span>
            </div>
            <ProgressBar percent={progressPercent} />
          </div>

          {allRequiredApproved && (
            <Alert type="info">
              Todas las secciones obligatorias están aprobadas. Ya puedes generar y descargar el documento final.
            </Alert>
          )}

          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {sections.map((section) => (
              <div
                key={section.id}
                className="dm-card"
                style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
              >
                <div>
                  <div style={{ fontWeight: 600 }}>
                    {section.order_index + 1}. {section.title}{" "}
                    {section.required && (
                      <span style={{ color: "var(--color-danger)", fontSize: 12 }}>*obligatoria</span>
                    )}
                  </div>
                  <div style={{ fontSize: 13, color: "var(--color-text-muted)" }}>
                    Regeneraciones usadas: {section.regeneration_count}/5
                  </div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                  <StatusBadge status={section.status} />
                  <Link to={sectionRoute(document.id, section)} className="dm-btn dm-btn-outline">
                    Abrir
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
