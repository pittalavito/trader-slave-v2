import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";
import { ApiError, type ApiErrorBody, api, unwrap } from "../../api/client";
import { isRunActive } from "../helpers/runStatus";
import type { BacktestRequest } from "../models/backtestModels";

/** While a backtest is waiting or running, the page reads it again this often. */
export const POLL_MS = 3000;

export const runsQuery = queryOptions({
  queryKey: ["backtest", "runs"],
  queryFn: () => unwrap(api.GET("/backtest/runs")),
  refetchInterval: (query) => (query.state.data?.some(isRunActive) ? POLL_MS : false),
});

export function reportQuery(runId: number) {
  return queryOptions({
    queryKey: ["backtest", "report", runId],
    queryFn: () => unwrap(api.GET("/backtest/runs/{run_id}", { params: { path: { run_id: runId } } })),
    refetchInterval: (query) => (query.state.data && isRunActive(query.state.data.run) ? POLL_MS : false),
  });
}

export const strategiesQuery = queryOptions({
  queryKey: ["backtest", "strategies"],
  queryFn: () => unwrap(api.GET("/backtest/strategies")),
});

export function useLaunchBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: BacktestRequest) => unwrap(api.POST("/backtest/runs", { body })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["backtest"] }),
  });
}

/** Launches a run again with the same settings and cost copy; resolves to the id of the new run. */
export function useRerunBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ runId, name }: { runId: number; name: string }) =>
      unwrap(api.POST("/backtest/runs/{run_id}/rerun", { params: { path: { run_id: runId } }, body: { name } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["backtest"] }),
  });
}

export function useStopBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (runId: number) => unwrap(api.POST("/backtest/runs/{run_id}/stop", { params: { path: { run_id: runId } } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["backtest"] }),
  });
}

export function useDeleteBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (runId: number) => {
      const { error, response } = await api.DELETE("/backtest/runs/{run_id}", { params: { path: { run_id: runId } } });
      if (!response.ok)
        throw new ApiError(response.status, (error as Partial<ApiErrorBody> | undefined)?.error?.code ?? "unexpected_error");
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["backtest"] }),
  });
}
