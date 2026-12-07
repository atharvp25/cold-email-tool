import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import type { TrackerStage } from "@/types/api";

export function useTracker() {
  return useQuery({
    queryKey: ["tracker"],
    queryFn: apiClient.getTracker,
  });
}

export function useAnalytics() {
  return useQuery({
    queryKey: ["analytics"],
    queryFn: apiClient.getAnalytics,
  });
}

export function usePersonAuditEvents(personId: string | null) {
  return useQuery({
    queryKey: ["events", personId],
    queryFn: () => apiClient.getPersonEvents(personId as string),
    enabled: Boolean(personId),
  });
}

export function useTrackerMutations(selectedPersonId: string | null) {
  const qc = useQueryClient();
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["tracker"] });
    qc.invalidateQueries({ queryKey: ["analytics"] });
    qc.invalidateQueries({ queryKey: ["drafts"] });
    qc.invalidateQueries({ queryKey: ["people"] });
    if (selectedPersonId) {
      qc.invalidateQueries({ queryKey: ["events", selectedPersonId] });
      qc.invalidateQueries({ queryKey: ["person", selectedPersonId] });
    }
  };

  const updateStage = useMutation({
    mutationFn: (vars: {
      personId: string;
      stage: TrackerStage;
      note?: string;
    }) => apiClient.updateTrackerStage(vars.personId, vars.stage, vars.note),
    onSuccess: refresh,
  });

  const addNote = useMutation({
    mutationFn: (vars: {
      personId: string;
      text: string;
      reminderAt: string | null;
    }) => apiClient.addNote(vars.personId, vars.text, vars.reminderAt),
    onSuccess: refresh,
  });

  return { updateStage, addNote };
}

