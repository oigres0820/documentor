import { useCallback, useEffect, useState } from "react";
import { documentService } from "../services/documentService";
import { extractErrorMessage } from "../services/apiClient";
import type { DocumentSummary } from "../types";

/** ViewModel para el Dashboard / Historial (RF17 adaptado: historial + borrado). */
export function useDocumentsViewModel() {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await documentService.list();
      setDocuments(data.sort((a, b) => (a.created_at < b.created_at ? 1 : -1)));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const upload = useCallback(
    async (file: File): Promise<DocumentSummary | null> => {
      setUploading(true);
      setUploadProgress(0);
      setError(null);
      try {
        const created = await documentService.upload(file, setUploadProgress);
        await refresh();
        return created;
      } catch (err) {
        setError(extractErrorMessage(err));
        return null;
      } finally {
        setUploading(false);
      }
    },
    [refresh]
  );

  const remove = useCallback(
    async (documentId: string) => {
      setError(null);
      try {
        await documentService.remove(documentId);
        await refresh();
      } catch (err) {
        setError(extractErrorMessage(err));
      }
    },
    [refresh]
  );

  return { documents, loading, error, uploading, uploadProgress, upload, remove, refresh };
}
