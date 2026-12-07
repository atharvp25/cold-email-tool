import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import type { DraftTemplate, DraftTone } from "@/types/api";

export function useDrafts() {
  return useQuery({
    queryKey: ["drafts"],
    queryFn: apiClient.listDrafts,
  });
}

export function useDraftMutations() {
  const qc = useQueryClient();
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["drafts"] });
    qc.invalidateQueries({ queryKey: ["people"] });
    qc.invalidateQueries({ queryKey: ["person"] });
  };

  const generateDrafts = useMutation({
    mutationFn: (vars: {
      personIds: string[];
      template?: DraftTemplate;
      tone?: DraftTone;
      resumeAttached?: boolean;
    }) => apiClient.generateDrafts(vars),
    onSuccess: refresh,
  });

  const editDraft = useMutation({
    mutationFn: (vars: {
      draftId: string;
      subject?: string;
      body?: string;
      resumeAttached?: boolean;
    }) =>
      apiClient.editDraft(vars.draftId, {
        subject: vars.subject,
        body: vars.body,
        resumeAttached: vars.resumeAttached,
      }),
    onSuccess: refresh,
  });

  const regenerateDraft = useMutation({
    mutationFn: (vars: {
      draftId: string;
      template?: DraftTemplate;
      tone?: DraftTone;
    }) =>
      apiClient.regenerateDraft(vars.draftId, {
        template: vars.template,
        tone: vars.tone,
      }),
    onSuccess: refresh,
  });

  const approveDraft = useMutation({
    mutationFn: (draftId: string) => apiClient.approveDraft(draftId),
    onSuccess: refresh,
  });

  const sendDraft = useMutation({
    mutationFn: (draftId: string) => apiClient.sendDraft(draftId),
    onSuccess: refresh,
  });

  const markSent = useMutation({
    mutationFn: (draftId: string) => apiClient.markDraftSent(draftId),
    onSuccess: refresh,
  });

  return {
    generateDrafts,
    editDraft,
    regenerateDraft,
    approveDraft,
    sendDraft,
    markSent,
  };
}

