import { DragEvent, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useDocumentsViewModel } from "../viewmodels/useDocumentsViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";

const MAX_SIZE_MB = 10;

/** RF01/RF04 — Pantalla de carga de plantilla (drag & drop o selección
 * manual), con validación de formato y tamaño en el cliente como primera
 * capa de RF04 (el backend valida de nuevo de forma autoritativa). */
export function UploadView() {
  const { upload, uploading, uploadProgress, error } = useDocumentsViewModel();
  const [dragOver, setDragOver] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const navigate = useNavigate();

  // RF04 — validación de formato/tamaño antes de subir, con mensaje claro en
  // español (la validación autoritativa ocurre en el backend).
  function validateAndUpload(file: File) {
    setLocalError(null);
    const extension = file.name.split(".").pop()?.toLowerCase();
    if (extension !== "docx") {
      setLocalError(
        extension === "doc"
          ? "El formato .doc (Word 97-2003) no es compatible. Guarda tu plantilla como .docx e inténtalo de nuevo."
          : "Formato de archivo no soportado. Sube un documento .docx."
      );
      return;
    }
    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      setLocalError(`El archivo supera el tamaño máximo permitido de ${MAX_SIZE_MB} MB.`);
      return;
    }
    upload(file).then((created) => {
      if (created) navigate(`/documents/${created.id}`);
    });
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) validateAndUpload(file);
  }

  return (
    <div className="dm-container" style={{ maxWidth: 640 }}>
      <h1>Cargar plantilla</h1>
      <p style={{ color: "var(--color-text-muted)" }}>
        Sube tu plantilla en formato <strong>.docx</strong> (máximo {MAX_SIZE_MB} MB). DocuMentor analizará su
        estructura, identificará las secciones pendientes y te guiará con preguntas para completarlas.
      </p>

      {(error || localError) && <Alert type="error">{localError ?? error}</Alert>}

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => inputRef.current?.click()}
        className="dm-card"
        style={{
          borderStyle: "dashed",
          borderWidth: 2,
          borderColor: dragOver ? "var(--color-accent)" : "var(--color-border)",
          textAlign: "center",
          padding: 48,
          cursor: "pointer",
          background: dragOver ? "#f0f8f6" : "var(--color-surface)",
        }}
      >
        {uploading ? (
          <div>
            <Spinner dark />
            <p>Subiendo archivo... {uploadProgress}%</p>
          </div>
        ) : (
          <>
            <p style={{ fontSize: 16, fontWeight: 600 }}>Arrastra tu archivo aquí</p>
            <p style={{ color: "var(--color-text-muted)" }}>o haz clic para seleccionarlo manualmente</p>
          </>
        )}
        <input
          ref={inputRef}
          type="file"
          accept=".docx"
          hidden
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) validateAndUpload(file);
          }}
        />
      </div>
    </div>
  );
}
