import { useCallback, useEffect, useRef, useState } from "react";
import { sectionService } from "../services/sectionService";
import { templateService } from "../services/templateService";
import { extractErrorMessage } from "../services/apiClient";
import type { DocumentSection, Question } from "../types";

export interface ChatTurn {
  questionId: string;
  question: string;
  answer: string | null;
}

/** ViewModel de la pantalla de conversación guiada (RF05-RF07, sección 21). */
export function useChatViewModel(documentId: string, sectionId: string) {
  const [section, setSection] = useState<DocumentSection | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [completed, setCompleted] = useState(false);
  // HU-02 / caso de uso "Explicar secciones": texto guía de la sección activa,
  // tomado de TemplateSection.instructions (plantilla activa), mostrado en ChatView.
  const [instructions, setInstructions] = useState<string | null>(null);
  const loadedQuestionIds = useRef<Set<string>>(new Set());

  const pushQuestion = useCallback((question: Question | null) => {
    setCurrentQuestion(question);
    if (question && !loadedQuestionIds.current.has(question.id)) {
      loadedQuestionIds.current.add(question.id);
      setTurns((prev) => [...prev, { questionId: question.id, question: question.question, answer: null }]);
    }
    setCompleted(question === null);
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sec, question, template] = await Promise.all([
        sectionService.get(documentId, sectionId),
        sectionService.nextQuestion(documentId, sectionId),
        templateService.getActive().catch(() => null),
      ]);
      setSection(sec);
      pushQuestion(question);
      const templateSection = template?.sections.find((s) => s.id === sec.template_section_id);
      setInstructions(templateSection?.instructions ?? null);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [documentId, sectionId, pushQuestion]);

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [documentId, sectionId]);

  const submitAnswer = useCallback(
    async (answer: string) => {
      if (!currentQuestion) return;
      setSubmitting(true);
      setError(null);
      try {
        setTurns((prev) =>
          prev.map((t) => (t.questionId === currentQuestion.id ? { ...t, answer } : t))
        );
        const next = await sectionService.submitResponse(documentId, sectionId, answer);
        pushQuestion(next);
        const refreshed = await sectionService.get(documentId, sectionId);
        setSection(refreshed);
      } catch (err) {
        setError(extractErrorMessage(err));
      } finally {
        setSubmitting(false);
      }
    },
    [currentQuestion, documentId, sectionId, pushQuestion]
  );

  const editAnswer = useCallback(
    async (questionId: string, newAnswer: string) => {
      setError(null);
      try {
        await sectionService.editResponse(documentId, sectionId, questionId, newAnswer);
        setTurns((prev) => prev.map((t) => (t.questionId === questionId ? { ...t, answer: newAnswer } : t)));
      } catch (err) {
        setError(extractErrorMessage(err));
      }
    },
    [documentId, sectionId]
  );

  return {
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
    reload: load,
  };
}
