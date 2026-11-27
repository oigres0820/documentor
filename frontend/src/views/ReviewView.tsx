import { Link, useParams } from "react-router-dom";
import { useReviewViewModel } from "../viewmodels/useReviewViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

// RF09/RF10/RF11/RF13/RF14 — panel de revisión: generar con IA, regenerar
// (máx. 5), editar manualmente, y aceptar/aprobar el contenido de la sección.
export function ReviewView() {
  const { documentId, sectionId } = useParams<{ documentId: string; sectionId: string }>();
  const {
    section,
    loading,
    busy,
    error,
    draftContent,
    setDraftContent,
    generate,
    regenerate,
    saveEdit,
    approve,
    regenerationsLeft,
    maxRegenerations,
  } = useReviewViewModel(documentId!, sectionId!);

  if (loading) {
    return (
      <div className="dm-container">
        <Spinner dark />
      </div>
    );
  }

  if (!section) {
    return (
      <div className="dm-container">
        <Alert type="error">{error ?? "Sección no encontrada."}</Alert>
      </div>
    );
  }

  const hasContent = section.content.trim().length > 0;

  return (
    <div className="dm-container" style={{ maxWidth: 800 }}>
      <Link to={`/documents/${documentId}`}>&larr; Volver al documento</Link>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ marginBottom: 4 }}>{section.title}</h1>
        <StatusBadge status={section.status} />
      </div>

      {error && <Alert type="error">{error}</Alert>}
      {section.approved && (
        <Alert type="info">
          Esta sección ya fue aprobada. Puedes editarla y volver a aprobarla si necesitas hacer un cambio.
        </Alert>
      )}

      <div className="dm-card">
        {!hasContent ? (
          <>
            <p>Aún no se ha generado contenido para esta sección.</p>
            <button className="dm-btn dm-btn-primary" onClick={() => generate(false)} disabled={busy}>
              {busy ? <Spinner /> : "Generar contenido con IA"}
            </button>
          </>
        ) : (
          <>
            <label className="dm-label">Contenido (puedes editarlo directamente en este campo)</label>
            <textarea
              className="dm-input"
              rows={12}
              value={draftContent}
              onChange={(e) => setDraftContent(e.target.value)}
              style={{ fontFamily: "inherit", resize: "vertical" }}
            />

            <div style={{ display: "flex", gap: 10, marginTop: 16, flexWrap: "wrap" }}>
              <button className="dm-btn dm-btn-accent" onClick={approve} disabled={busy}>
                {busy ? <Spinner /> : "Aceptar"}
              </button>
              <button
                className="dm-btn dm-btn-outline"
                onClick={saveEdit}
                disabled={busy || draftContent === section.content}
              >
                Guardar edición manual
              </button>
              <button className="dm-btn dm-btn-outline" onClick={regenerate} disabled={busy || regenerationsLeft <= 0}>
                Regenerar ({regenerationsLeft}/{maxRegenerations} restantes)
              </button>
            </div>
            {regenerationsLeft <= 0 && (
              <Alert type="warning">
                Alcanzaste el límite máximo de {maxRegenerations} regeneraciones para esta sección. Puedes seguir
                editando el contenido manualmente.
              </Alert>
            )}
          </>
        )}
      </div>
    </div>
  );
}
