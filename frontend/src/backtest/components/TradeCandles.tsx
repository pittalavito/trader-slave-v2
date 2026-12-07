import { useComputedColorScheme } from "@mantine/core";
import {
  CandlestickSeries,
  createChart,
  createSeriesMarkers,
  type IChartApi,
  LineStyle,
  type SeriesMarker,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";
import { useEffect, useRef } from "react";
import { barOf, toPoints } from "../../shared/chartBars";
import { type ChartColors, chartOptions, colorsFor } from "../../shared/chartTheme";
import { nearestTrade, type TradeMarker } from "../helpers/tradeMarkers";
import type { TradeResponse } from "../models/backtestModels";

const FOCUS_BARS = 60; // bars shown before the entry and after the exit of the chosen trade

export type CandlesProps = {
  candles: Parameters<typeof toPoints>[0];
  step: number;
  markers: TradeMarker[];
  selected: TradeResponse | undefined;
  onPick: (tradeId: number) => void;
  language: string;
  lineLabels: { entry: string; stop: string };
};

/** The canvas chart of the trades: candles, markers, entry and stop lines; a click picks the nearest trade. */
export function TradeCandles({ candles, step, markers, selected, onPick, language, lineLabels }: CandlesProps) {
  const box = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const colors = colorsFor(useComputedColorScheme("light"));
  const pick = useRef({ markers, step, onPick });
  pick.current = { markers, step, onPick };

  useEffect(() => {
    if (!box.current) return;
    const created = createChart(box.current, chartOptions(colors, language));
    created.subscribeClick((param) => {
      if (param.time === undefined) return;
      const found = nearestTrade(pick.current.markers, param.time as number, pick.current.step);
      if (found !== null) pick.current.onPick(found);
    });
    chart.current = created;
    return () => {
      created.remove();
      chart.current = null;
    };
  }, [colors, language]);

  useEffect(
    () => drawTrades(chart.current, { candles, step, markers, selected, colors, lineLabels }),
    [candles, step, markers, selected, colors, lineLabels],
  );

  return <div ref={box} style={{ height: 400 }} data-testid="trade-chart" />;
}

type DrawInput = Omit<CandlesProps, "onPick" | "language"> & { colors: ChartColors };

function drawTrades(api: IChartApi | null, { candles, step, markers, selected, colors, lineLabels }: DrawInput) {
  if (!api) return;
  for (const pane of api.panes()) for (const series of pane.getSeries()) api.removeSeries(series);
  const series = api.addSeries(CandlestickSeries, {
    upColor: colors.up,
    downColor: colors.down,
    borderVisible: false,
    wickUpColor: colors.up,
    wickDownColor: colors.down,
  });
  const points = toPoints(candles, step);
  series.setData(points);
  const first = points[0]?.time ?? 0;
  const last = points.at(-1)?.time ?? 0;
  // Only the trades inside the loaded candles: the others would pile up on the edge of the chart.
  const inside = markers.filter((marker) => marker.time >= first && marker.time <= last);
  createSeriesMarkers(
    series,
    inside.map((marker) => toSeriesMarker(marker, colors)),
  );
  if (!selected || points.length === 0) return;
  const from = Math.max(first, barOf(selected.opened_at, step) - FOCUS_BARS * step);
  const to = Math.min(last, barOf(selected.closed_at ?? selected.opened_at, step) + FOCUS_BARS * step);
  api.timeScale().setVisibleRange({ from: from as UTCTimestamp, to: to as UTCTimestamp });
  series.createPriceLine({ price: Number(selected.entry_price), color: colors.accent, lineWidth: 1, title: lineLabels.entry });
  series.createPriceLine({
    price: Number(selected.stop_price),
    color: colors.down,
    lineWidth: 1,
    lineStyle: LineStyle.Dotted,
    title: lineLabels.stop,
  });
}

function toSeriesMarker(marker: TradeMarker, colors: ChartColors): SeriesMarker<Time> {
  if (marker.markerType === "exit")
    return { time: marker.time, position: "aboveBar", color: colors.text, shape: "circle", text: marker.text };
  const isLong = marker.markerType === "long";
  return {
    time: marker.time,
    position: isLong ? "belowBar" : "aboveBar",
    color: isLong ? colors.up : colors.down,
    shape: isLong ? "arrowUp" : "arrowDown",
    text: marker.text,
  };
}
