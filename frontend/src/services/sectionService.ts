import { apiClient } from "./apiClient";
import type { DocumentSection, Question } from "../types";

/** Consumo del API de secciones (RF05-RF14): preguntas guiadas, respuestas,
 * generación/regeneración con IA, edición manual y aprobación. */
export const sectionService = {
  async list(documentId: string): Promise<DocumentSection[]> {
    const { data } = await apiClient.get<DocumentSection[]>(`/documents/${documentId}/sections`);
    return data;
  },

  async get(documentId: string, sectionId: string): Promise<DocumentSection> {
    const { data } = await apiClient.get<DocumentSection>(`/documents/${documentId}/sections/${sectionId}`);
    return data;
  },

  // RF05 — siguiente pregunta guiada pendiente de la sección.
  async nextQuestion(documentId: string, sectionId: string): Promise<Question | null> {
    const { data } = await apiClient.post<Question | null>(
      `/documents/${documentId}/sections/${sectionId}/questions`
    );
    return data;
  },

  // RF06/RF07/RF08 — registra la respuesta; el backend decide si hace falta
  // una pregunta de seguimiento (RF07) o si reutiliza el valor (RF08).
  async submitResponse(
    documentId: string,
    sectionId: string,
    answer: string,
    skip = false
  ): Promise<Question | null> {
    const { data } = await apiClient.post<Question | null>(
      `/documents/${documentId}/sections/${sectionId}/responses?skip=${skip}`,
      { answer }
    );
    return data;
  },

  // RF06 — edita una respuesta ya proporcionada ("Editar respuesta anterior").
  async editResponse(
    documentId: string,
    sectionId: string,
    questionId: string,
    answer: string
  ): Promise<void> {
    await apiClient.put(`/documents/${documentId}/sections/${sectionId}/responses/${questionId}`, { answer });
  },

  // RF09/RF10 — genera contenido con IA (botón "Generar contenido con IA").
  async generate(documentId: string, sectionId: string, skipMissing = false): Promise<DocumentSection> {
    const { data } = await apiClient.post<DocumentSection>(
      `/documents/${documentId}/sections/${sectionId}/generate`,
      { skip_missing: skipMissing }
    );
    return data;
  },

  // RF14 — solicita una nueva propuesta (máximo 5 por sección; el backend
  // responde HTTP 429 al superarlo).
  async regenerate(documentId: string, sectionId: string): Promise<DocumentSection> {
    const { data } = await apiClient.post<DocumentSection>(
      `/documents/${documentId}/sections/${sectionId}/regenerate`
    );
    return data;
  },

  // RF13 — edición manual del contenido generado (campo de texto simple).
  async editContent(documentId: string, sectionId: string, content: string): Promise<DocumentSection> {
    const { data } = await apiClient.put<DocumentSection>(`/documents/${documentId}/sections/${sectionId}`, {
      content,
    });
    return data;
  },

  // RF14 — aprueba el contenido de la sección como definitivo.
  async approve(documentId: string, sectionId: string): Promise<DocumentSection> {
    const { data } = await apiClient.post<DocumentSection>(
      `/documents/${documentId}/sections/${sectionId}/approve`
    );
    return data;
  },
};
