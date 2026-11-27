import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useDocumentDetailViewModel } from "../viewmodels/useDocumentDetailViewModel";
import { useDownloadViewModel } from "../viewmodels/useDownloadViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";

// RF15/RF16 — resumen del documento completado y botón de descarga final.
export function DownloadView() {
  const { documentId } = useParams<{ documentId: string }>();
  const { document, sections, loading, allRequiredApproved, progressPercent } = useDocumentDetailViewModel(documentId);
  const { downloading, error, download } = useDownloadViewModel(documentId!, document?.original_filename ?? "documento.docx");
  const [acknowledged, setAcknowledged] = useState(false);

  if (loading || !document) {
    return (
      <div className="dm-container">
        <Spinner dark />
      </div>
    );
  }

  const requiredCount = sections.filter((s) => s.required).length;

  return (
    <div className="dm-container" style={{ maxWidth: 640 }}>
      <Link to={`/documents/${documentId}`}>&larr; Volver al documento</Link>
      <h1>Descargar documento final</h1>

      <div className="dm-card">
        <p>
          <strong>{document.original_filename}</strong>
        </p>
        <p style={{ color: "var(--color-text-muted)" }}>
          {sections.filter((s) => s.approved).length} de {requiredCount} secciones obligatorias aprobadas (
          {progressPercent}%).
        </p>

        {!allRequiredApproved && (
          <Alert type="warning">
            Aún faltan secciones obligatorias por aprobar. Complétalas antes de generar el documento final.
          </Alert>
        )}

        <Alert type="warning">
          El contenido generado por inteligencia artificial debe ser revisado y validado por ti. La responsabilidad
          sobre la veracidad, pertinencia y uso académico del documento final es tuya, conforme a las políticas de
          integridad académica de tu institución.
        </Alert>

        <label style={{ display: "flex", alignItems: "flex-start", gap: 8, fontSize: 14, marginBottom: 16 }}>
          <input type="checkbox" checked={acknowledged} onChange={(e) => setAcknowledged(e.target.checked)} />
          He revisado el contenido de todas las secciones y asumo la responsabilidad sobre el documento final.
        </label>

        {error && <Alert type="error">{error}</Alert>}

        <button
          className="dm-btn dm-btn-accent"
          onClick={download}
          disabled={!allRequiredApproved || !acknowledged || downloading}
        >
          {downloading ? <Spinner /> : "Descargar documento (.docx)"}
        </button>
      </div>
    </div>
  );
}
