import { useCallback, useEffect, useState } from "react";
import { documentService } from "../services/documentService";
import { extractErrorMessage } from "../services/apiClient";
import type { Preview } from "../types";

/** ViewModel de la vista previa en texto plano organizada por sección (RF12). */
export function usePreviewViewModel(documentId: string) {
  const [preview, setPreview] = useState<Preview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await documentService.preview(documentId);
      setPreview(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [documentId]);

  useEffect(() => {
    load();
  }, [load]);

  return { preview, loading, error, reload: load };
}
