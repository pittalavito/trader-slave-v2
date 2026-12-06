import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";
import { ApiError, type ApiErrorBody, api, unwrap } from "../api/client";
import type { components } from "../api/schema";

export type Run = components["schemas"]["RunResponse"];
export type Report = components["schemas"]["ReportResponse"];
export type Metrics = components["schemas"]["MetricsResponse"];
export type Trade = components["schemas"]["TradeResponse"];
export type EngineEvent = components["schemas"]["EventResponse"];
export type BacktestForm = components["schemas"]["BacktestRequest"];
export type StrategyForm = components["schemas"]["StrategyRequest"];
export type CostProfile = components["schemas"]["CostProfileResponse"];

/** While a backtest is waiting or running, the page reads it again this often. */
export const POLL_MS = 3000;

export function isRunActive(run: Run): boolean {
  return run.status === "queued" || run.status === "running";
}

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

export const profilesQuery = queryOptions({
  queryKey: ["backtest", "profiles"],
  queryFn: () => unwrap(api.GET("/backtest/cost-profiles")),
});

export const strategiesQuery = queryOptions({
  queryKey: ["backtest", "strategies"],
  queryFn: () => unwrap(api.GET("/backtest/strategies")),
});

export function useLaunchBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: BacktestForm) => unwrap(api.POST("/backtest/runs", { body })),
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
