import { Grid, Group, Paper, SegmentedControl, Select, Text, Title } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { anomaliesQuery } from "../api/chartQueries";
import { chosenMarket, type MarketSearch } from "../helpers/marketSearch";
import { type AnomalyResponse, TIMEFRAME_SECONDS, TIMEFRAMES, type Timeframe } from "../models/chartModels";
import type { MarketSummaryResponse } from "../models/marketModels";
import { AnomalyList } from "./AnomalyList";
import { MarketChart } from "./MarketChart";

/** Bars loaded after the selected anomaly, so it sits in the first page with some context on both sides. */
const BARS_AFTER_ANOMALY = 500;

type Props = { markets: MarketSummaryResponse[]; search: MarketSearch; onSearch: (change: Partial<MarketSearch>) => void };

/** Candles of one market at any timeframe, with the anomalies to decide next to them. */
export function ChartTab({ markets, search, onSearch }: Props) {
  const { t } = useTranslation();
  const timeframe = search.timeframe ?? "1h";
  const market = chosenMarket(markets, search.market);
  if (!market) return <Text c="dimmed">{t("market.summary.empty")}</Text>;
  return (
    <>
      <Group mb="md" gap="sm">
        <Select
          aria-label={t("chart.market")}
          data={markets.map((item) => ({
            value: String(item.market_id),
            label: `${item.symbol} ${t(`market.types.${item.market_type}`)}`,
          }))}
          value={String(market.market_id)}
          onChange={(value) => onSearch({ market: Number(value), at: undefined, anomaly: undefined })}
          allowDeselect={false}
          searchable
          w={240}
        />
        <SegmentedControl
          aria-label={t("chart.timeframe")}
          data={TIMEFRAMES}
          value={timeframe}
          onChange={(value) => onSearch({ timeframe: value as Timeframe })}
        />
      </Group>
      <MarketView market={market} timeframe={timeframe} search={search} onSearch={onSearch} />
    </>
  );
}

type ViewProps = { market: MarketSummaryResponse; timeframe: Timeframe; search: MarketSearch; onSearch: Props["onSearch"] };

function MarketView({ market, timeframe, search, onSearch }: ViewProps) {
  const { t } = useTranslation();
  const anomalies = useQuery(anomaliesQuery(market.market_id));
  const items = anomalies.data?.items ?? [];
  const selected = items.find((item) => item.id === search.anomaly);
  const select = (anomaly: AnomalyResponse) => {
    const end = new Date(anomaly.end_time).getTime() + BARS_AFTER_ANOMALY * TIMEFRAME_SECONDS[timeframe] * 1000;
    onSearch({ market: market.market_id, anomaly: anomaly.id, at: new Date(end).toISOString() });
  };
  const isPerpetual = market.market_type === "perpetual";
  return (
    <Grid>
      <Grid.Col span={{ base: 12, md: 8, lg: 9 }}>
        <Paper withBorder p="sm" radius="md">
          <MarketChart
            marketId={market.market_id}
            timeframe={timeframe}
            at={search.at}
            isPerpetual={isPerpetual}
            anomalies={items}
            selected={selected}
          />
          <Text size="xs" c="dimmed" mt="xs">
            {isPerpetual ? `${t("chart.intro")} ${t("chart.funding")}` : t("chart.intro")}
          </Text>
        </Paper>
      </Grid.Col>
      <Grid.Col span={{ base: 12, md: 4, lg: 3 }}>
        <Paper withBorder p="sm" radius="md">
          <Title order={4} mb="xs">
            {t("chart.anomalies")}
          </Title>
          <AnomalyList
            anomalies={items}
            total={anomalies.data?.total ?? 0}
            isLocked={market.locked_until !== null}
            selectedId={selected?.id}
            onSelect={select}
          />
        </Paper>
      </Grid.Col>
    </Grid>
  );
}
