import { FormEvent, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useChatViewModel } from "../viewmodels/useChatViewModel";
import { Alert } from "../components/Alert";
import { Spinner } from "../components/Spinner";

export function ChatView() {
  const { documentId, sectionId } = useParams<{ documentId: string; sectionId: string }>();
  const {
    section,
    instructions,
    turns,
    currentQuestion,
    loading,
    submitting,
    error,
    completed,
    submitAnswer,
    editAnswer,
  } = useChatViewModel(documentId!, sectionId!);
  const [draft, setDraft] = useState("");
  const [showInstructions, setShowInstructions] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const scrollRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [turns]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!draft.trim()) return;
    const text = draft;
    setDraft("");
    await submitAnswer(text);
  }

  function startEdit(questionId: string, currentAnswer: string) {
    setEditingId(questionId);
    setEditDraft(currentAnswer);
  }

  async function saveEdit(questionId: string) {
    await editAnswer(questionId, editDraft);
    setEditingId(null);
  }

  if (loading) {
    return (
      <div className="dm-container">
        <Spinner dark />
      </div>
    );
  }

  return (
    <div className="dm-container" style={{ maxWidth: 720 }}>
      <Link to={`/documents/${documentId}`}>&larr; Volver al documento</Link>
      <h1 style={{ marginBottom: 4 }}>{section?.title}</h1>
      <p style={{ color: "var(--color-text-muted)", marginTop: 0 }}>
        Responde las preguntas de DocuMentor para completar esta sección. Puedes editar una respuesta anterior en
        cualquier momento.
      </p>

      {/* HU-02 / caso de uso "Explicar secciones": el estudiante puede pedirle al
          asistente que le explique brevemente qué debe contener esta sección. */}
      {instructions && (
        <div className="dm-card" style={{ marginBottom: 16 }}>
          <button
            type="button"
            onClick={() => setShowInstructions((v) => !v)}
            className="dm-btn dm-btn-outline"
            style={{ width: "100%", textAlign: "left" }}
          >
            {showInstructions ? "Ocultar" : "¿Qué debe contener esta sección?"}
          </button>
          {showInstructions && (
            <p style={{ marginBottom: 0, color: "var(--color-text-muted)" }}>{instructions}</p>
          )}
        </div>
      )}

      {error && <Alert type="error">{error}</Alert>}

      <div className="dm-card">
        <div className="dm-chat-scroll" ref={scrollRef}>
          {turns.map((turn) => (
            <div key={turn.questionId} style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              <div className="dm-chat-bubble dm-chat-bubble-assistant">{turn.question}</div>
              {turn.answer !== null && (
                <div style={{ display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 4 }}>
                  {editingId === turn.questionId ? (
                    <div style={{ width: "100%", display: "flex", gap: 8 }}>
                      <textarea
                        className="dm-input"
                        value={editDraft}
                        onChange={(e) => setEditDraft(e.target.value)}
                        rows={2}
                        style={{ flex: 1 }}
                      />
                      <button className="dm-btn dm-btn-accent" onClick={() => saveEdit(turn.questionId)}>
                        Guardar
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="dm-chat-bubble dm-chat-bubble-user">{turn.answer}</div>
                      <button
                        onClick={() => startEdit(turn.questionId, turn.answer!)}
                        style={{
                          background: "none",
                          border: "none",
                          color: "var(--color-text-muted)",
                          fontSize: 12,
                          cursor: "pointer",
                          padding: 0,
                        }}
                      >
                        Editar respuesta anterior
                      </button>
                    </>
                  )}
                </div>
              )}
            </div>
          ))}
          {completed && (
            <div className="dm-chat-bubble dm-chat-bubble-assistant">
              Ya tengo toda la información necesaria para esta sección. Puedes ir al panel de revisión para generar
              el contenido con IA.
            </div>
          )}
        </div>

        {!completed && currentQuestion && (
          <form onSubmit={handleSubmit} style={{ display: "flex", gap: 8, marginTop: 16 }}>
            <input
              className="dm-input"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Escribe tu respuesta..."
              disabled={submitting}
              autoFocus
            />
            <button type="submit" className="dm-btn dm-btn-primary" disabled={submitting || !draft.trim()}>
              {submitting ? <Spinner /> : "Enviar"}
            </button>
          </form>
        )}

        {completed && (
          <button
            className="dm-btn dm-btn-accent"
            style={{ marginTop: 16 }}
            onClick={() => navigate(`/documents/${documentId}/sections/${sectionId}/review`)}
          >
            Ir a revisión de la sección
          </button>
        )}
      </div>
    </div>
  );
}
