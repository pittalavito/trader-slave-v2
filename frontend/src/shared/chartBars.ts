import type { UTCTimestamp } from "lightweight-charts";
import type { components } from "../api/schema";
import type { ChartPoint } from "./CandleChart";

/** Bars of whitespace added at most for one gap: enough to see it, without flooding the chart. */
const MAX_GAP_BARS = 10_000;

type CandleResponse = components["schemas"]["CandleResponse"];

/** Unix seconds of an ISO time, the time unit of the charts. */
export function seconds(time: string): UTCTimestamp {
  return Math.floor(new Date(time).getTime() / 1000) as UTCTimestamp;
}

/** Start of the bar of the timeframe that contains the time (bars start at multiples of the timeframe, like the database). */
export function barOf(time: string, step: number): UTCTimestamp {
  const at = seconds(time);
  return (at - (at % step)) as UTCTimestamp;
}

/** Candles as chart points, with empty bars where candles are missing: otherwise the chart would close the gap. */
export function toPoints(candles: CandleResponse[], step: number): ChartPoint[] {
  const points: ChartPoint[] = [];
  for (const candle of candles) {
    const time = seconds(candle.open_time);
    const previous = points.at(-1)?.time;
    if (previous !== undefined) {
      const missing = Math.min((time - previous) / step - 1, MAX_GAP_BARS);
      for (let i = 1; i <= missing; i++) points.push({ time: (previous + i * step) as UTCTimestamp });
    }
    points.push({
      time,
      open: Number(candle.open),
      high: Number(candle.high),
      low: Number(candle.low),
      close: Number(candle.close),
      volume: Number(candle.volume),
      approximated: candle.approximated,
    });
  }
  return points;
}
