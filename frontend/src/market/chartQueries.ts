import { infiniteQueryOptions, queryOptions, useMutation, useQueryClient } from "@tanstack/react-query";
import { api, unwrap } from "../api/client";
import type { components } from "../api/schema";

export type Candle = components["schemas"]["CandleResponse"];
export type Anomaly = components["schemas"]["AnomalyResponse"];
export type Timeframe = components["schemas"]["Timeframe"];

export const TIMEFRAMES: Timeframe[] = ["1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"];
export const TIMEFRAME_SECONDS: Record<Timeframe, number> = {
  "1m": 60,
  "3m": 180,
  "5m": 300,
  "15m": 900,
  "30m": 1800,
  "1h": 3600,
  "4h": 14400,
  "1d": 86400,
};
export const PAGE_SIZE = 2000;
/** At most 10 pages (20,000 candles) stay loaded: the far ones are dropped, so memory stays small on 5 years of 1m. */
const MAX_PAGES = 10;

type PageParam = { before?: string; after?: string };

/** Candles in pages: the first one ends at `at` (or is the latest), then older and newer pages while scrolling. */
export function candlesQuery(marketId: number, timeframe: Timeframe, at: string | undefined) {
  return infiniteQueryOptions({
    queryKey: ["market", "chart", marketId, "candles", timeframe, at ?? "latest"],
    queryFn: ({ pageParam }: { pageParam: PageParam }) =>
      unwrap(
        api.GET("/market/{market_id}/candles", {
          params: { path: { market_id: marketId }, query: { timeframe, limit: PAGE_SIZE, ...pageParam } },
        }),
      ),
    initialPageParam: (at ? { before: at } : {}) as PageParam,
    getPreviousPageParam: (first: Candle[]): PageParam | undefined =>
      first.length < PAGE_SIZE ? undefined : { before: first[0].open_time },
    getNextPageParam: (last: Candle[]): PageParam | undefined =>
      at && last.length > 0 ? { after: last[last.length - 1].open_time } : undefined,
    maxPages: MAX_PAGES,
  });
}

export function fundingQuery(marketId: number, start: string, end: string, isEnabled: boolean) {
  return queryOptions({
    queryKey: ["market", "chart", marketId, "funding", start, end],
    queryFn: () => unwrap(api.GET("/market/{market_id}/funding", { params: { path: { market_id: marketId }, query: { start, end } } })),
    enabled: isEnabled,
  });
}

/** The anomalies still to review of the market (the first 100, oldest first). */
export function anomaliesQuery(marketId: number) {
  return queryOptions({
    queryKey: ["market", "chart", marketId, "anomalies"],
    queryFn: () => unwrap(api.GET("/market/{market_id}/anomalies", { params: { path: { market_id: marketId }, query: { limit: 100 } } })),
  });
}

export type Decision = "fill" | "keep";

export function useDecideAnomaly() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, decision, note }: { id: number; decision: Decision; note: string }) => {
      const options = { params: { path: { anomaly_id: id } }, body: { note } };
      return unwrap(
        decision === "fill"
          ? api.POST("/market/anomalies/{anomaly_id}/fill", options)
          : api.POST("/market/anomalies/{anomaly_id}/keep", options),
      );
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["market"] }),
  });
}
