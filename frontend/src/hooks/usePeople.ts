import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import type { PeopleQueryFilters } from "@/types/api";

export function usePeople(filters: PeopleQueryFilters) {
  return useQuery({
    queryKey: ["people", filters],
    queryFn: () => apiClient.listPeople(filters),
  });
}

export function usePersonDetail(personId: string | null) {
  return useQuery({
    queryKey: ["person", personId],
    queryFn: () => apiClient.getPersonDetail(personId as string),
    enabled: Boolean(personId),
  });
}

export function usePeopleMutations(selectedPersonId: string | null) {
  const qc = useQueryClient();
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["people"] });
    if (selectedPersonId) {
      qc.invalidateQueries({ queryKey: ["person", selectedPersonId] });
    }
  };

  const toggleDnc = useMutation({
    mutationFn: (vars: { personId: string; doNotContact: boolean }) =>
      apiClient.setDoNotContact(vars.personId, vars.doNotContact),
    onSuccess: refresh,
  });

  const addToTracker = useMutation({
    mutationFn: (vars: { personId: string; stage?: string }) =>
      apiClient.addToTracker(vars.personId, vars.stage ?? "new"),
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

  const deleteNote = useMutation({
    mutationFn: (noteId: string) => apiClient.deleteNote(noteId),
    onSuccess: refresh,
  });

  return { toggleDnc, addToTracker, addNote, deleteNote };
}
