import { queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../api/client";
import type { components } from "../api/schema";
import { isActive } from "./flow";

export type ImportJob = components["schemas"]["ImportJobResponse"];
export type ImportRequest = components["schemas"]["MarketImportRequest"];
export type MarketSummary = components["schemas"]["MarketSummaryResponse"];
export type Coin = components["schemas"]["ImportCoinType"];
export type MarketType = components["schemas"]["MarketType"];

export const COINS: Coin[] = ["SOL", "BTC", "ETH"];
export const MARKET_TYPES: MarketType[] = ["spot", "perpetual"];

/** While an import is waiting or running, the page reads the data again this often. */
export const POLL_MS = 2500;

export const importsQuery = queryOptions({
  queryKey: ["market", "imports"],
  queryFn: () => unwrap(api.GET("/market/imports")),
  refetchInterval: (query) => (query.state.data?.some(isActive) ? POLL_MS : false),
});

export function summaryQuery(isImportActive: boolean) {
  return queryOptions({
    queryKey: ["market", "summary"],
    queryFn: () => unwrap(api.GET("/market/summary")),
    refetchInterval: isImportActive ? POLL_MS : false,
  });
}

export function useStartImport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (body: ImportRequest) => unwrap(api.POST("/market/imports", { body })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["market"] }),
  });
}

export function useStopImport() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (jobId: number) => unwrap(api.POST("/market/imports/{job_id}/stop", { params: { path: { job_id: jobId } } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["market"] }),
  });
}

function useMarketCommand<T>(call: (marketId: number) => Promise<T>) {
  const queryClient = useQueryClient();
  return useMutation({ mutationFn: call, onSuccess: () => queryClient.invalidateQueries({ queryKey: ["market"] }) });
}

export function useUpdateMarket() {
  return useMarketCommand((marketId) => unwrap(api.POST("/market/{market_id}/update", { params: { path: { market_id: marketId } } })));
}

export function useLockMarket() {
  return useMarketCommand((marketId) => unwrap(api.POST("/market/{market_id}/lock", { params: { path: { market_id: marketId } } })));
}

export function useUnlockMarket() {
  return useMarketCommand((marketId) => unwrap(api.POST("/market/{market_id}/unlock", { params: { path: { market_id: marketId } } })));
}
