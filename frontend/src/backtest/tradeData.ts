import type { UTCTimestamp } from "lightweight-charts";
import { barOf } from "../market/chartData";
import type { EngineEvent, Trade } from "./queries";

/** "L3" for the third trade when it is long, "S3" when short: same names in the chart, the buttons and the table. */
export function tradeLabel(trade: Trade, number: number): string {
  return `${trade.direction === "long" ? "L" : "S"}${number}`;
}

/** Trade numbers in the order they opened (1 = first trade of the run). */
export function tradeNumbers(trades: Trade[]): Map<number, number> {
  return new Map(trades.map((trade, index) => [trade.id, index + 1]));
}

export type TradeMarker = { time: UTCTimestamp; kind: "long" | "short" | "exit"; text: string; tradeId: number };

/** One arrow at each entry and one dot at each exit, on the bar of the timeframe that holds it, in time order. */
export function tradeMarkers(trades: Trade[], numbers: Map<number, number>, step: number): TradeMarker[] {
  const markers = trades.flatMap((trade): TradeMarker[] => {
    const number = numbers.get(trade.id) ?? 0;
    const entry: TradeMarker = {
      time: barOf(trade.opened_at, step),
      kind: trade.direction,
      text: tradeLabel(trade, number),
      tradeId: trade.id,
    };
    if (!trade.closed_at) return [entry];
    return [entry, { time: barOf(trade.closed_at, step), kind: "exit", text: `X${number}`, tradeId: trade.id }];
  });
  return markers.sort((a, b) => a.time - b.time);
}

/** The trade whose entry or exit is closest to the clicked time, if within `maxBars` bars. */
export function nearestTrade(markers: TradeMarker[], time: number, step: number, maxBars = 3): number | null {
  let best: TradeMarker | null = null;
  for (const marker of markers) {
    if (!best || Math.abs(marker.time - time) < Math.abs(best.time - time)) best = marker;
  }
  return best && Math.abs(best.time - time) <= maxBars * step ? best.tradeId : null;
}

/** Where the chart starts reading candles: some bars before the trade, or the start of the run. */
export function windowStart(trade: Trade | undefined, periodStart: string, step: number, barsBefore = 150): string {
  if (!trade) return new Date(new Date(periodStart).getTime() - 1000).toISOString();
  return new Date(new Date(trade.opened_at).getTime() - barsBefore * step * 1000).toISOString();
}

const LEADING_KINDS: EngineEvent["event_type"][] = ["signal", "order_sent", "order_expired", "order_to_market"];

/** The events of a trade: its own, plus the signal and orders that led to it (same strategy and market, after the
 * previous trade there closed and up to the entry), which the engine writes before the position exists. */
export function tradeEvents(trades: Trade[], events: EngineEvent[], trade: Trade): EngineEvent[] {
  const previous = trades
    .filter(
      (item) => item.run_strategy_id === trade.run_strategy_id && item.market_id === trade.market_id && item.opened_at < trade.opened_at,
    )
    .at(-1);
  const after = previous?.closed_at ?? "";
  return events.filter(
    (event) =>
      event.position_id === trade.id ||
      (event.position_id === null &&
        LEADING_KINDS.includes(event.event_type) &&
        event.run_strategy_id === trade.run_strategy_id &&
        event.market_id === trade.market_id &&
        event.time >= after &&
        event.time <= trade.opened_at),
  );
}
