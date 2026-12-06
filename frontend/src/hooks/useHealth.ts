import { useQuery } from "@tanstack/react-query";
import { apiClient } from "@/api/client";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: apiClient.getHealth,
    refetchInterval: 30_000,
    retry: 2,
  });
}

