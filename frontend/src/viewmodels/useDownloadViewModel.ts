import { useCallback, useState } from "react";
import { documentService } from "../services/documentService";
import { extractErrorMessage } from "../services/apiClient";

/** ViewModel de la pantalla de descarga final (RF15-RF16, sección 21 y 31). */
export function useDownloadViewModel(documentId: string, filename: string) {
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [acknowledged, setAcknowledged] = useState(false);

  const download = useCallback(async () => {
    setDownloading(true);
    setError(null);
    try {
      const blob = await documentService.downloadBlob(documentId);
      const url = window.URL.createObjectURL(blob);
      const link = window.document.createElement("a");
      link.href = url;
      const base = filename.replace(/\.docx$/i, "");
      link.download = `${base}_DocuMentor.docx`;
      window.document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setDownloading(false);
    }
  }, [documentId, filename]);

  return { downloading, error, download, acknowledged, setAcknowledged };
}
