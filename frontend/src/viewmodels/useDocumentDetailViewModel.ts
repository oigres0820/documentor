import { useCallback, useEffect, useState } from "react";
import { documentService } from "../services/documentService";
import { sectionService } from "../services/sectionService";
import { extractErrorMessage } from "../services/apiClient";
import type { AnalyzeResult, DocumentSection, DocumentSummary } from "../types";

/** ViewModel de la pantalla "documento" (lista de secciones y su estado). */
export function useDocumentDetailViewModel(documentId: string | undefined) {
  const [document, setDocument] = useState<DocumentSummary | null>(null);
  const [sections, setSections] = useState<DocumentSection[]>([]);
  const [analyzeResult, setAnalyzeResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    if (!documentId) return;
    setLoading(true);
    setError(null);
    try {
      const [doc, secs] = await Promise.all([
        documentService.get(documentId),
        sectionService.list(documentId).catch(() => [] as DocumentSection[]),
      ]);
      setDocument(doc);
      setSections(secs.sort((a, b) => a.order_index - b.order_index));
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [documentId]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const analyze = useCallback(async () => {
    if (!documentId) return;
    setAnalyzing(true);
    setError(null);
    try {
      const result = await documentService.analyze(documentId);
      setAnalyzeResult(result);
      await refresh();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  }, [documentId, refresh]);

  const requiredSections = sections.filter((s) => s.required);
  const approvedRequiredCount = requiredSections.filter((s) => s.approved).length;
  const progressPercent =
    requiredSections.length === 0 ? 0 : Math.round((approvedRequiredCount / requiredSections.length) * 100);
  const allRequiredApproved = requiredSections.length > 0 && approvedRequiredCount === requiredSections.length;

  return {
    document,
    sections,
    analyzeResult,
    loading,
    analyzing,
    error,
    analyze,
    refresh,
    requiredSections,
    approvedRequiredCount,
    progressPercent,
    allRequiredApproved,
  };
}
