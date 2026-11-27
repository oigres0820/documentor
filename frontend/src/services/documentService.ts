import { apiClient } from "./apiClient";
import type { AnalyzeResult, DocumentSummary, Preview } from "../types";

/** Consumo del API de documentos (RF01-RF04, RF12, RF15-RF17). */
export const documentService = {
  // RF17 (adaptado) — historial de documentos del usuario autenticado.
  async list(): Promise<DocumentSummary[]> {
    const { data } = await apiClient.get<DocumentSummary[]>("/documents");
    return data;
  },

  async get(documentId: string): Promise<DocumentSummary> {
    const { data } = await apiClient.get<DocumentSummary>(`/documents/${documentId}`);
    return data;
  },

  // RF01 — sube la plantilla .docx con indicador de progreso (RNF04).
  async upload(file: File, onProgress?: (percent: number) => void): Promise<DocumentSummary> {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await apiClient.post<DocumentSummary>("/documents", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) onProgress(Math.round((evt.loaded / evt.total) * 100));
      },
    });
    return data;
  },

  // RF02/RF03/RF04 — analiza la estructura del documento cargado.
  async analyze(documentId: string): Promise<AnalyzeResult> {
    const { data } = await apiClient.post<AnalyzeResult>(`/documents/${documentId}/analyze`);
    return data;
  },

  // RF17 (adaptado) — eliminación manual de un documento del historial.
  async remove(documentId: string): Promise<void> {
    await apiClient.delete(`/documents/${documentId}`);
  },

  // RF12 — vista previa en texto plano del documento en elaboración.
  async preview(documentId: string): Promise<Preview> {
    const { data } = await apiClient.get<Preview>(`/documents/${documentId}/preview`);
    return data;
  },

  // RF15/RF16 — descarga del documento final .docx.
  async downloadBlob(documentId: string): Promise<Blob> {
    const { data } = await apiClient.get(`/documents/${documentId}/download`, { responseType: "blob" });
    return data;
  },
};
