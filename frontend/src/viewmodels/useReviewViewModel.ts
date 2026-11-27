import { useCallback, useEffect, useState } from "react";
import { sectionService } from "../services/sectionService";
import { extractErrorMessage } from "../services/apiClient";
import type { DocumentSection } from "../types";

const MAX_REGENERATIONS = 5;

/** ViewModel del panel de revisión por sección: Aceptar / Regenerar / Editar (RF13-RF14). */
export function useReviewViewModel(documentId: string, sectionId: string) {
  const [section, setSection] = useState<DocumentSection | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [draftContent, setDraftContent] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const sec = await sectionService.get(documentId, sectionId);
      setSection(sec);
      setDraftContent(sec.content);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [documentId, sectionId]);

  useEffect(() => {
    load();
  }, [load]);

  const generate = useCallback(
    async (skipMissing = false) => {
      setBusy(true);
      setError(null);
      try {
        const sec = await sectionService.generate(documentId, sectionId, skipMissing);
        setSection(sec);
        setDraftContent(sec.content);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setBusy(false);
      }
    },
    [documentId, sectionId]
  );

  const regenerate = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const sec = await sectionService.regenerate(documentId, sectionId);
      setSection(sec);
      setDraftContent(sec.content);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }, [documentId, sectionId]);

  const saveEdit = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const sec = await sectionService.editContent(documentId, sectionId, draftContent);
      setSection(sec);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }, [documentId, sectionId, draftContent]);

  const approve = useCallback(async () => {
    setBusy(true);
    setError(null);
    try {
      const sec = await sectionService.approve(documentId, sectionId);
      setSection(sec);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }, [documentId, sectionId]);

  const regenerationsLeft = section ? Math.max(0, MAX_REGENERATIONS - section.regeneration_count) : MAX_REGENERATIONS;

  return {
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
    maxRegenerations: MAX_REGENERATIONS,
  };
}
