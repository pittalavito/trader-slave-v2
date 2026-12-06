import type { UTCTimestamp } from "lightweight-charts";
import type { Band, ChartPoint, Marker } from "../shared/CandleChart";
import type { Anomaly, Candle } from "./chartQueries";

type FundingRow = { time: string; rate: string };

/** Bars of whitespace added at most for one gap: enough to see it, without flooding the chart. */
const MAX_GAP_BARS = 10_000;

export function seconds(time: string): UTCTimestamp {
  return Math.floor(new Date(time).getTime() / 1000) as UTCTimestamp;
}

/** Start of the bar of the timeframe that contains the time (bars start at multiples of the timeframe, like the database). */
export function barOf(time: string, step: number): UTCTimestamp {
  const at = seconds(time);
  return (at - (at % step)) as UTCTimestamp;
}

/** Candles as chart points, with empty bars where candles are missing: otherwise the chart would close the gap. */
export function toPoints(candles: Candle[], step: number): ChartPoint[] {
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

/** Funding as a step line in %, carried on every bar so the time axis keeps only the candle times. */
export function toFunding(points: ChartPoint[], rows: FundingRow[]): { time: UTCTimestamp; value: number }[] {
  const rates = rows.map((row) => ({ time: seconds(row.time), value: Number(row.rate) * 100 }));
  const line: { time: UTCTimestamp; value: number }[] = [];
  let index = -1;
  for (const point of points) {
    while (index + 1 < rates.length && rates[index + 1].time <= point.time) index++;
    if (index >= 0) line.push({ time: point.time, value: rates[index].value });
  }
  return line;
}

/** "B1" for the first gap, "S1" for the first suspicious candle, "C1" for the first corrected one: same labels in list and chart. */
export function anomalyLabels(anomalies: Anomaly[]): Map<number, string> {
  const counts: Record<Anomaly["anomaly_type"], number> = { gap: 0, suspicious: 0, corrected: 0 };
  const prefix: Record<Anomaly["anomaly_type"], string> = { gap: "B", suspicious: "S", corrected: "C" };
  return new Map(anomalies.map((anomaly) => [anomaly.id, `${prefix[anomaly.anomaly_type]}${++counts[anomaly.anomaly_type]}`]));
}

export function toBands(anomalies: Anomaly[], labels: Map<number, string>, step: number): Band[] {
  return anomalies
    .filter((anomaly) => anomaly.anomaly_type === "gap")
    .map((gap) => ({
      from: barOf(gap.start_time, step),
      to: (barOf(gap.end_time, step) + step) as UTCTimestamp,
      label: labels.get(gap.id) ?? "",
    }));
}

export function toMarkers(anomalies: Anomaly[], labels: Map<number, string>, step: number): Marker[] {
  return anomalies
    .filter((anomaly) => anomaly.anomaly_type !== "gap")
    .map((anomaly) => ({ time: barOf(anomaly.start_time, step), label: labels.get(anomaly.id) ?? "" }))
    .sort((a, b) => a.time - b.time);
}
