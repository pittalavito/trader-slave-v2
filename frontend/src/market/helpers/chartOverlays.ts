import type { UTCTimestamp } from "lightweight-charts";
import type { Band, ChartPoint, Marker } from "../../shared/CandleChart";
import { barOf, seconds } from "../../shared/chartBars";
import type { AnomalyResponse } from "../models/chartModels";

type FundingRow = { time: string; rate: string };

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
export function anomalyLabels(anomalies: AnomalyResponse[]): Map<number, string> {
  const counts: Record<AnomalyResponse["anomaly_type"], number> = { gap: 0, suspicious: 0, corrected: 0 };
  const prefix: Record<AnomalyResponse["anomaly_type"], string> = { gap: "B", suspicious: "S", corrected: "C" };
  return new Map(anomalies.map((anomaly) => [anomaly.id, `${prefix[anomaly.anomaly_type]}${++counts[anomaly.anomaly_type]}`]));
}

export function toBands(anomalies: AnomalyResponse[], labels: Map<number, string>, step: number): Band[] {
  return anomalies
    .filter((anomaly) => anomaly.anomaly_type === "gap")
    .map((gap) => ({
      from: barOf(gap.start_time, step),
      to: (barOf(gap.end_time, step) + step) as UTCTimestamp,
      label: labels.get(gap.id) ?? "",
    }));
}

export function toMarkers(anomalies: AnomalyResponse[], labels: Map<number, string>, step: number): Marker[] {
  return anomalies
    .filter((anomaly) => anomaly.anomaly_type !== "gap")
    .map((anomaly) => ({ time: barOf(anomaly.start_time, step), label: labels.get(anomaly.id) ?? "" }))
    .sort((a, b) => a.time - b.time);
}
