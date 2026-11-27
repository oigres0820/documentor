import { Link } from "react-router-dom";
import { useDocumentsViewModel } from "../viewmodels/useDocumentsViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";
import { StatusBadge } from "../components/StatusBadge";

export function DashboardView() {
  const { documents, loading, error, remove } = useDocumentsViewModel();

  async function handleDelete(id: string, filename: string) {
    if (window.confirm(`¿Eliminar el documento "${filename}"? Esta acción no se puede deshacer.`)) {
      await remove(id);
    }
  }

  return (
    <div className="dm-container">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <h1 style={{ margin: 0 }}>Historial de documentos</h1>
        <Link to="/documents/new" className="dm-btn dm-btn-accent">
          + Cargar plantilla
        </Link>
      </div>

      {error && <Alert type="error">{error}</Alert>}

      {loading ? (
        <Spinner dark />
      ) : documents.length === 0 ? (
        <div className="dm-card">
          <p>Todavía no has cargado ningún documento.</p>
          <Link to="/documents/new" className="dm-btn dm-btn-primary">
            Cargar mi primera plantilla
          </Link>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {documents.map((doc) => (
            <div
              key={doc.id}
              className="dm-card"
              style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}
            >
              <div>
                <div style={{ fontWeight: 600 }}>{doc.original_filename}</div>
                <div style={{ fontSize: 13, color: "var(--color-text-muted)" }}>
                  Creado: {new Date(doc.created_at).toLocaleString("es-CO")}
                </div>
                {doc.error_message && (
                  <div style={{ fontSize: 13, color: "var(--color-danger)", marginTop: 4 }}>{doc.error_message}</div>
                )}
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
                <StatusBadge status={doc.status} />
                <Link to={`/documents/${doc.id}`} className="dm-btn dm-btn-outline">
                  Abrir
                </Link>
                <button className="dm-btn dm-btn-danger" onClick={() => handleDelete(doc.id, doc.original_filename)}>
                  Eliminar
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
