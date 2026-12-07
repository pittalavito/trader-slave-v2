import type { TFunction } from "i18next";
import { formatDate } from "../../shared/format";
import type { ImportJobResponse, MarketImportRequest, MarketSummaryResponse, Stage } from "../models/marketModels";

/** One import running plus one waiting at most: the backend refuses more (code "job_queue_full"). */
export const MAX_ACTIVE_IMPORTS = 2;

/** Measured on the local PC: download and save of one month of one market. */
export const SECONDS_PER_MARKET_MONTH = 6;

export function isActive(job: ImportJobResponse): boolean {
  return job.status === "pending" || job.status === "running";
}

export function isQueueFull(jobs: ImportJobResponse[]): boolean {
  return jobs.filter(isActive).length >= MAX_ACTIVE_IMPORTS;
}

/** "SOL/USDT spot" for coin SOL and type spot: the symbol as the summary shows it. */
export function marketKey(symbol: string, type: string): string {
  return `${symbol} ${type}`;
}

export function requestKeys(request: MarketImportRequest): string[] {
  return request.coins.flatMap((coin) => request.market_types.map((type) => marketKey(`${coin}/USDT`, type)));
}

export function anomaliesToReview(market: MarketSummaryResponse): number {
  return market.gaps_to_review + market.suspicious_to_review;
}

export function stageOf(market: MarketSummaryResponse, activeJobs: ImportJobResponse[]): Stage {
  const key = marketKey(market.symbol, market.market_type);
  if (activeJobs.some((job) => requestKeys(job.request).includes(key))) return "loading";
  if (market.locked_until) return "locked";
  return anomaliesToReview(market) > 0 ? "toReview" : "checked";
}

/** Calendar months from the month of `since` to the month of `today`, both included. */
export function monthsUntil(since: string, today: Date = new Date()): number {
  const start = new Date(since);
  return Math.max(1, (today.getUTCFullYear() - start.getUTCFullYear()) * 12 + today.getUTCMonth() - start.getUTCMonth() + 1);
}

/** Upper bound in minutes: months already stored are skipped, so the import can be shorter. */
export function estimateMinutes(marketMonths: number): number {
  return Math.max(1, Math.ceil((marketMonths * SECONDS_PER_MARKET_MONTH) / 60));
}

/** "SOL" for "SOL/USDT". */
export function coinOf(market: MarketSummaryResponse): string {
  return market.symbol.split("/")[0];
}

export type MarketFilters = { q?: string; coin?: string; type?: string; stage?: Stage };

/** The markets matching the filters of the Markets tab; the stage filter needs the active imports like the table. */
export function filterMarkets(
  markets: MarketSummaryResponse[],
  filters: MarketFilters,
  activeJobs: ImportJobResponse[],
): MarketSummaryResponse[] {
  const query = filters.q?.trim().toUpperCase() ?? "";
  return markets.filter(
    (market) =>
      (query === "" || marketKey(market.symbol, market.market_type).toUpperCase().includes(query)) &&
      (!filters.coin || coinOf(market) === filters.coin) &&
      (!filters.type || market.market_type === filters.type) &&
      (!filters.stage || stageOf(market, activeJobs) === filters.stage),
  );
}

/** "SOL, BTC · spot, perpetui · dal 1 dic 2025" */
export function describeRequest(job: ImportJobResponse, t: TFunction, language: string): string {
  const types = job.request.market_types.map((type) => t(`market.types.${type}`)).join(", ");
  return `${job.request.coins.join(", ")} · ${types} · ${t("market.since", { date: formatDate(job.request.since, language) })}`;
}

/** Start date proposed by the form: one year ago, as YYYY-MM-DD. */
export function oneYearAgo(today: Date = new Date()): string {
  const date = new Date(Date.UTC(today.getUTCFullYear() - 1, today.getUTCMonth(), today.getUTCDate()));
  return date.toISOString().slice(0, 10);
}
