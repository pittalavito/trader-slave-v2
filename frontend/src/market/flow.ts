import type { ImportJob, ImportRequest, MarketSummary } from "./queries";

/** One import running plus one waiting at most: the backend refuses more (code "job_queue_full"). */
export const MAX_ACTIVE_IMPORTS = 2;
/** Measured on the local PC: download and save of one month of one market. */
export const SECONDS_PER_MARKET_MONTH = 6;

/** Where a stored market is on the data path; each stage has one action (the running import is stopped from its box). */
export type Stage = "loading" | "toReview" | "checked" | "locked";

export function isActive(job: ImportJob): boolean {
  return job.status === "pending" || job.status === "running";
}

export function isQueueFull(jobs: ImportJob[]): boolean {
  return jobs.filter(isActive).length >= MAX_ACTIVE_IMPORTS;
}

/** "SOL/USDT spot" for coin SOL and type spot: the symbol as the summary shows it. */
export function marketKey(symbol: string, type: string): string {
  return `${symbol} ${type}`;
}

export function requestKeys(request: ImportRequest): string[] {
  return request.coins.flatMap((coin) => request.market_types.map((type) => marketKey(`${coin}/USDT`, type)));
}

export function anomaliesToReview(market: MarketSummary): number {
  return market.gaps_to_review + market.suspicious_to_review;
}

export function stageOf(market: MarketSummary, activeJobs: ImportJob[]): Stage {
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
export function coinOf(market: MarketSummary): string {
  return market.symbol.split("/")[0];
}

export type MarketFilters = { q?: string; coin?: string; type?: string; stage?: Stage };

/** The markets matching the filters of the Markets tab; the stage filter needs the active imports like the table. */
export function filterMarkets(markets: MarketSummary[], filters: MarketFilters, activeJobs: ImportJob[]): MarketSummary[] {
  const query = filters.q?.trim().toUpperCase() ?? "";
  return markets.filter(
    (market) =>
      (query === "" || marketKey(market.symbol, market.market_type).toUpperCase().includes(query)) &&
      (!filters.coin || coinOf(market) === filters.coin) &&
      (!filters.type || market.market_type === filters.type) &&
      (!filters.stage || stageOf(market, activeJobs) === filters.stage),
  );
}
