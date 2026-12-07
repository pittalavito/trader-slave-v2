import { useComputedColorScheme } from "@mantine/core";
import { AreaSeries, createChart, type IChartApi, LineSeries, LineStyle, type UTCTimestamp } from "lightweight-charts";
import { useEffect, useRef } from "react";
import { seconds } from "../../shared/chartBars";
import { chartOptions, colorsFor } from "../../shared/chartTheme";
import type { ReportResponse } from "../models/backtestModels";

/** Equity of the run, the buy-and-hold line (dashed) and the drawdown below, in % from the peak. */
export function EquityChart({ points, language }: { points: ReportResponse["equity"]; language: string }) {
  const box = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const colors = colorsFor(useComputedColorScheme("light"));

  useEffect(() => {
    if (!box.current) return;
    const api = createChart(box.current, chartOptions(colors, language));
    chart.current = api;
    return () => {
      api.remove();
      chart.current = null;
    };
  }, [colors, language]);

  useEffect(() => {
    const api = chart.current;
    if (!api) return;
    for (const pane of api.panes()) for (const series of pane.getSeries()) api.removeSeries(series);
    // A trade closing on the hour saves two points at the same time: the chart takes one per time, the last.
    const unique = points.filter((point, i) => i === points.length - 1 || seconds(points[i + 1].time) !== seconds(point.time));
    const times = unique.map((point) => seconds(point.time));
    api
      .addSeries(LineSeries, { color: colors.accent, lineWidth: 2 })
      .setData(unique.map((point, i) => ({ time: times[i], value: Number(point.equity) })));
    api
      .addSeries(LineSeries, { color: colors.muted, lineWidth: 2, lineStyle: LineStyle.Dashed, lastValueVisible: false })
      .setData(
        unique.flatMap((point, i) => (point.buy_hold === null ? [] : [{ time: times[i] as UTCTimestamp, value: Number(point.buy_hold) }])),
      );
    const drawdown = api.addSeries(
      AreaSeries,
      { lineColor: colors.down, topColor: colors.gap, bottomColor: colors.gap, lineWidth: 1, priceFormat: { type: "percent" } },
      1,
    );
    drawdown.setData(unique.map((point, i) => ({ time: times[i], value: -Number(point.drawdown) * 100 })));
    api.panes()[0]?.setStretchFactor(3);
    api.panes()[1]?.setStretchFactor(1);
    api.timeScale().fitContent();
  }, [points, colors]);

  return <div ref={box} style={{ height: 380 }} data-testid="equity-chart" />;
}
