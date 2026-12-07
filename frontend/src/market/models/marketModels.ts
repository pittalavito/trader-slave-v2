import type { components } from "../../api/schema";

export type ImportJobResponse = components["schemas"]["ImportJobResponse"];
export type MarketImportRequest = components["schemas"]["MarketImportRequest"];
export type MarketSummaryResponse = components["schemas"]["MarketSummaryResponse"];
export type ImportCoinType = components["schemas"]["ImportCoinType"];
export type MarketType = components["schemas"]["MarketType"];

export const COINS: ImportCoinType[] = ["SOL", "BTC", "ETH"];

export const MARKET_TYPES: MarketType[] = ["spot", "perpetual"];

/** Where a stored market is on the data path; each stage has one action (the running import is stopped from its box). */
export type Stage = "loading" | "toReview" | "checked" | "locked";
