import { useComputedColorScheme } from "@mantine/core";
import {
  type CandlestickData,
  CandlestickSeries,
  createChart,
  createSeriesMarkers,
  HistogramSeries,
  type IChartApi,
  LineSeries,
  type SeriesMarker,
  type Time,
  type UTCTimestamp,
  type WhitespaceData,
} from "lightweight-charts";
import { useEffect, useRef, useState } from "react";
import { type ChartColors, chartOptions, colorsFor } from "./chartTheme";

export type CandlePoint = CandlestickData<UTCTimestamp> & { volume: number; approximated: boolean };
export type ChartPoint = CandlePoint | WhitespaceData<UTCTimestamp>;
export type Band = { from: UTCTimestamp; to: UTCTimestamp; label: string };
export type Marker = { time: UTCTimestamp; label: string };

type Props = {
  points: ChartPoint[];
  funding?: { time: UTCTimestamp; value: number }[];
  markers: Marker[];
  bands: Band[];
  focus?: { from: UTCTimestamp; to: UTCTimestamp };
  onNearEdge: (side: "left" | "right") => void;
  language: string;
};

const EDGE_BARS = 200; // load the next page when fewer bars than this are left out of view

/** Lightweight Charts (TradingView): candles, volume, funding pane, marked candles and shaded gaps; times in the viewer's zone. */
export function CandleChart({ points, funding, markers, bands, focus, onNearEdge, language }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const [bandBoxes, setBandBoxes] = useState<{ left: number; width: number; label: string }[]>([]);
  const colors = colorsFor(useComputedColorScheme("light"));
  const edge = useRef(onNearEdge);
  edge.current = onNearEdge;

  useEffect(() => {
    if (!box.current) return;
    const api = createChart(box.current, chartOptions(colors, language));
    chart.current = api;
    return () => {
      api.remove();
      chart.current = null;
    };
  }, [colors, language]);

  useEffect(() => draw(chart.current, { points, funding, markers, colors }), [points, funding, markers, colors]);

  useEffect(() => {
    const api = chart.current;
    if (!api) return;
    const update = () => setBandBoxes(placeBands(api, bands));
    const watchEdges = () => {
      const range = api.timeScale().getVisibleLogicalRange();
      if (!range) return;
      if (range.from < EDGE_BARS) edge.current("left");
      if (range.to > points.length - EDGE_BARS) edge.current("right");
    };
    api.timeScale().subscribeVisibleLogicalRangeChange(update);
    api.timeScale().subscribeVisibleLogicalRangeChange(watchEdges);
    update();
    return () => {
      api.timeScale().unsubscribeVisibleLogicalRangeChange(update);
      api.timeScale().unsubscribeVisibleLogicalRangeChange(watchEdges);
    };
  }, [bands, points.length]);

  useEffect(() => {
    if (focus && chart.current && points.length > 0) chart.current.timeScale().setVisibleRange(focus);
  }, [focus, points.length]);

  return (
    <div ref={box} style={{ position: "relative", height: funding ? 520 : 420 }} data-testid="candle-chart">
      {bandBoxes.map((band) => (
        <div key={`${band.left}-${band.label}`} style={{ ...bandStyle(colors), left: band.left, width: band.width }}>
          <span style={{ fontSize: 11, fontWeight: 600, color: colors.down, padding: 4 }}>{band.label}</span>
        </div>
      ))}
    </div>
  );
}

type DrawInput = { points: ChartPoint[]; funding?: Props["funding"]; markers: Marker[]; colors: ChartColors };

/** Replaces the series with the new data, keeping in view the same candles when older ones are added on the left. */
function draw(api: IChartApi | null, { points, funding, markers, colors }: DrawInput) {
  if (!api) return;
  const range = api.timeScale().getVisibleLogicalRange();
  const previousFirst = api.panes()[0]?.getSeries()[0]?.data()[0]?.time;
  for (const pane of api.panes()) for (const series of pane.getSeries()) api.removeSeries(series);
  const candles = api.addSeries(CandlestickSeries, {
    upColor: colors.up,
    downColor: colors.down,
    borderVisible: false,
    wickUpColor: colors.up,
    wickDownColor: colors.down,
  });
  candles.setData(
    points.map((point) => ("open" in point && point.approximated ? { ...point, color: colors.muted, wickColor: colors.muted } : point)),
  );
  createSeriesMarkers(
    candles,
    markers.map((m): SeriesMarker<Time> => ({ time: m.time, position: "aboveBar", color: colors.warn, shape: "arrowDown", text: m.label })),
  );
  const volume = api.addSeries(HistogramSeries, {
    priceScaleId: "volume",
    priceFormat: { type: "volume" },
    color: colors.volume,
    lastValueVisible: false,
  });
  volume.priceScale().applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } });
  volume.setData(points.map((point) => ("open" in point ? { time: point.time, value: point.volume } : { time: point.time })));
  if (funding) {
    const line = api.addSeries(
      LineSeries,
      { color: colors.accent, lineWidth: 2, lineType: 1, priceFormat: { type: "percent", precision: 4 } },
      1,
    );
    line.setData(funding);
    api.panes()[0]?.setStretchFactor(4); // candles take four fifths of the height, funding the rest
    api.panes()[1]?.setStretchFactor(1);
  }
  const shift = previousFirst === undefined ? -1 : points.findIndex((point) => point.time === previousFirst);
  if (range && shift > 0) api.timeScale().setVisibleLogicalRange({ from: range.from + shift, to: range.to + shift });
}

function placeBands(api: IChartApi, bands: Band[]) {
  const scale = api.timeScale();
  return bands.flatMap((band) => {
    const left = scale.timeToCoordinate(band.from);
    const right = scale.timeToCoordinate(band.to);
    return left === null || right === null ? [] : [{ left, width: Math.max(4, right - left), label: band.label }];
  });
}

function bandStyle(colors: ChartColors) {
  return {
    position: "absolute",
    top: 0,
    height: 380,
    zIndex: 3,
    pointerEvents: "none",
    background: colors.gap,
    borderLeft: `1px dashed ${colors.down}`,
    borderRight: `1px dashed ${colors.down}`,
  } as const;
}
