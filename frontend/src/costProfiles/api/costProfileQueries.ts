import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";
import { ApiError, type ApiErrorBody, api, unwrap } from "../../api/client";
import type { CostProfileRequest } from "../models/costProfileModels";

export const profilesQuery = queryOptions({
  queryKey: ["costProfiles"],
  queryFn: () => unwrap(api.GET("/cost-profiles")),
});

/** Creates a profile when `id` is missing, otherwise saves the new values of that profile. */
export function useSaveProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id?: number; body: CostProfileRequest }) =>
      unwrap(
        id === undefined
          ? api.POST("/cost-profiles", { body })
          : api.PUT("/cost-profiles/{profile_id}", { params: { path: { profile_id: id } }, body }),
      ),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["costProfiles"] }),
  });
}

export function useDeleteProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (id: number) => {
      const { error, response } = await api.DELETE("/cost-profiles/{profile_id}", { params: { path: { profile_id: id } } });
      if (!response.ok)
        throw new ApiError(response.status, (error as Partial<ApiErrorBody> | undefined)?.error?.code ?? "unexpected_error");
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["costProfiles"] }),
  });
}
