import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiClient } from "@/api/client";
import type { QuestionnaireInput } from "@/types/api";

export function useProfile() {
  return useQuery({
    queryKey: ["profile"],
    queryFn: apiClient.getProfile,
  });
}

export function useProfileMutations() {
  const qc = useQueryClient();
  const invalidateAll = () => {
    qc.invalidateQueries({ queryKey: ["profile"] });
    qc.invalidateQueries({ queryKey: ["people"] });
    qc.invalidateQueries({ queryKey: ["health"] });
  };

  const uploadResume = useMutation({
    mutationFn: (file: File) => apiClient.uploadResume(file),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      qc.invalidateQueries({ queryKey: ["people"] });
    },
  });

  const loadSample = useMutation({
    mutationFn: (sampleName: string) => apiClient.loadSampleResume(sampleName),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      qc.invalidateQueries({ queryKey: ["people"] });
    },
  });

  const saveAnswers = useMutation({
    mutationFn: (payload: QuestionnaireInput) => apiClient.saveAnswers(payload),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      qc.invalidateQueries({ queryKey: ["people"] });
    },
  });

  const addFact = useMutation({
    mutationFn: (vars: {
      section: "fromResume" | "fromAnswers";
      category: string;
      text: string;
    }) => apiClient.addFact(vars.section, vars.category, vars.text),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      qc.invalidateQueries({ queryKey: ["people"] });
    },
  });

  const updateFact = useMutation({
    mutationFn: (vars: {
      factId: string;
      patch: { text?: string; removed?: boolean };
    }) => apiClient.updateFact(vars.factId, vars.patch),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      qc.invalidateQueries({ queryKey: ["people"] });
    },
  });

  const confirmProfile = useMutation({
    mutationFn: () => apiClient.confirmProfile(),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      invalidateAll();
    },
  });

  const deleteProfile = useMutation({
    mutationFn: () => apiClient.deleteProfile(),
    onSuccess: (data) => {
      qc.setQueryData(["profile"], data);
      invalidateAll();
    },
  });

  return {
    uploadResume,
    loadSample,
    saveAnswers,
    addFact,
    updateFact,
    confirmProfile,
    deleteProfile,
  };
}
