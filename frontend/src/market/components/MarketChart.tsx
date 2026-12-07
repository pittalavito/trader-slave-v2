import { Loader, Text } from "@mantine/core";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import type { UTCTimestamp } from "lightweight-charts";
import { useMemo } from "react";
import { useTranslation } from "react-i18next";
import { CandleChart } from "../../shared/CandleChart";
import { barOf, toPoints } from "../../shared/chartBars";
import { candlesQuery, fundingQuery } from "../api/chartQueries";
import { anomalyLabels, toBands, toFunding, toMarkers } from "../helpers/chartOverlays";
import { type AnomalyResponse, TIMEFRAME_SECONDS, type Timeframe } from "../models/chartModels";

type Props = {
  marketId: number;
  timeframe: Timeframe;
  at?: string;
  isPerpetual: boolean;
  anomalies: AnomalyResponse[];
  selected?: AnomalyResponse;
};

const FOCUS_BARS = 60; // bars shown on each side of the selected anomaly

/** Candles of the market loaded in pages while scrolling, with the anomalies to review drawn on them and funding below. */
export function MarketChart({ marketId, timeframe, at, isPerpetual, anomalies, selected }: Props) {
  const { t, i18n } = useTranslation();
  const step = TIMEFRAME_SECONDS[timeframe];
  const pages = useInfiniteQuery(candlesQuery(marketId, timeframe, at));
  const candles = useMemo(() => pages.data?.pages.flat() ?? [], [pages.data]);
  const points = useMemo(() => toPoints(candles, step), [candles, step]);
  const first = candles[0]?.open_time ?? "";
  const end = candles.length > 0 ? new Date((barOf(candles[candles.length - 1].open_time, step) + step) * 1000).toISOString() : "";
  const fundingRows = useQuery(fundingQuery(marketId, first, end, isPerpetual && candles.length > 0));
  const funding = useMemo(
    () => (isPerpetual ? toFunding(points, fundingRows.data ?? []) : undefined),
    [isPerpetual, points, fundingRows.data],
  );
  const labels = useMemo(() => anomalyLabels(anomalies), [anomalies]);
  const bands = useMemo(() => toBands(anomalies, labels, step), [anomalies, labels, step]);
  const markers = useMemo(() => toMarkers(anomalies, labels, step), [anomalies, labels, step]);
  const focus = useMemo(() => {
    if (!selected) return undefined;
    const from = (barOf(selected.start_time, step) - FOCUS_BARS * step) as UTCTimestamp;
    return { from, to: (barOf(selected.end_time, step) + FOCUS_BARS * step) as UTCTimestamp };
  }, [selected, step]);

  if (pages.isPending) return <Loader size="sm" />;
  if (pages.isError) return <Text c="red">{t("market.errors.unexpected_error")}</Text>;
  if (points.length === 0) return <Text c="dimmed">{t("chart.empty")}</Text>;

  const loadMore = (side: "left" | "right") => {
    if (pages.isFetching) return;
    if (side === "left" && pages.hasPreviousPage) void pages.fetchPreviousPage();
    if (side === "right" && pages.hasNextPage) void pages.fetchNextPage();
  };
  return (
    <CandleChart
      points={points}
      funding={funding}
      markers={markers}
      bands={bands}
      focus={focus}
      onNearEdge={loadMore}
      language={i18n.language}
    />
  );
}
