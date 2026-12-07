import type { components } from "../../api/schema";

export type CandleResponse = components["schemas"]["CandleResponse"];
export type AnomalyResponse = components["schemas"]["AnomalyResponse"];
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

export type Decision = "fill" | "keep";
