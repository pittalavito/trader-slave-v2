import { TIMEFRAMES, type Timeframe } from "../models/chartModels";
import { MARKET_TYPES, type MarketSummaryResponse, type MarketType, type Stage } from "../models/marketModels";
import { anomaliesToReview } from "./importFlow";

export const MARKET_TABS = ["markets", "imports", "chart", "settings"] as const;

export type MarketTab = (typeof MARKET_TABS)[number];

const STAGES: readonly Stage[] = ["loading", "toReview", "checked", "locked"];

/** Everything the Market data page keeps in its address: open tab, filters of the markets, chart position. */
export type MarketSearch = {
  tab?: MarketTab;
  q?: string;
  coin?: string;
  type?: MarketType;
  stage?: Stage;
  market?: number;
  timeframe?: Timeframe;
  at?: string;
  anomaly?: number;
};

function oneOf<T extends string>(values: readonly T[], value: unknown): T | undefined {
  return values.includes(value as T) ? (value as T) : undefined;
}

function text(value: unknown): string | undefined {
  return typeof value === "string" && value !== "" ? value : undefined;
}

function id(value: unknown): number | undefined {
  const number = Number(value);
  return value === undefined || value === "" || !Number.isInteger(number) ? undefined : number;
}

/** Reads the address safely: unknown or broken values are dropped instead of breaking the page. */
export function parseMarketSearch(search: Record<string, unknown>): MarketSearch {
  return {
    tab: oneOf(MARKET_TABS, search.tab),
    q: text(search.q),
    coin: text(search.coin),
    type: oneOf(MARKET_TYPES, search.type),
    stage: oneOf(STAGES, search.stage),
    market: id(search.market),
    timeframe: oneOf(TIMEFRAMES, search.timeframe),
    at: text(search.at),
    anomaly: id(search.anomaly),
  };
}

/** Without a market in the address the tab opens the first one with anomalies to review, else the first one. */
export function chosenMarket(markets: MarketSummaryResponse[], marketId?: number): MarketSummaryResponse | undefined {
  return (
    markets.find((market) => market.market_id === marketId) ??
    markets.find((market) => anomaliesToReview(market) > 0 && !market.locked_until) ??
    markets[0]
  );
}
