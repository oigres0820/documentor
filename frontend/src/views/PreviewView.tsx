import { Link, useParams } from "react-router-dom";
import { usePreviewViewModel } from "../viewmodels/usePreviewViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

// RF12 — vista previa en texto plano, organizada por sección.
export function PreviewView() {
  const { documentId } = useParams<{ documentId: string }>();
  const { preview, loading, error } = usePreviewViewModel(documentId!);

  if (loading) {
    return (
      <div className="dm-container">
        <Spinner dark />
      </div>
    );
  }

  return (
    <div className="dm-container" style={{ maxWidth: 800 }}>
      <Link to={`/documents/${documentId}`}>&larr; Volver al documento</Link>
      <h1>Vista previa del documento</h1>
      <p style={{ color: "var(--color-text-muted)" }}>
        Vista previa en texto plano, organizada por sección. No refleja el formato visual final (fuente, sangría);
        eso se aplica automáticamente al generar el documento final.
      </p>

      {error && <Alert type="error">{error}</Alert>}

      {preview && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          {preview.sections.map((section) => (
            <div key={section.order_index} className="dm-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <h3 style={{ margin: 0 }}>
                  {section.order_index + 1}. {section.title}
                </h3>
                <StatusBadge status={section.status} />
              </div>
              <p style={{ whiteSpace: "pre-wrap", marginBottom: 0 }}>
                {section.content.trim() || <em style={{ color: "var(--color-text-muted)" }}>Sin contenido todavía.</em>}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
