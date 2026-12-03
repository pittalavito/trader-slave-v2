import { Anchor, Grid, Group, Paper, SegmentedControl, Stack, Text, Title } from "@mantine/core";
import { useQuery, useSuspenseQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { AnomalyList } from "../market/AnomalyList";
import { type Anomaly, anomaliesQuery, TIMEFRAME_SECONDS, TIMEFRAMES, type Timeframe } from "../market/chartQueries";
import { MarketChart } from "../market/MarketChart";
import { summaryQuery } from "../market/queries";

export type ChartSearch = { market: number; timeframe?: Timeframe; at?: string; anomaly?: number };

/** Bars loaded after the selected anomaly, so it sits in the first page with some context on both sides. */
const BARS_AFTER_ANOMALY = 500;

/** Admin page of one market: candles at any timeframe with the anomalies to decide next to them. */
export function MarketChartPage({ search }: { search: ChartSearch }) {
  const { t } = useTranslation();
  const navigate = useNavigate({ from: "/market-data/chart" });
  const timeframe = search.timeframe ?? "1h";
  const { data: markets } = useSuspenseQuery(summaryQuery(false));
  const anomalies = useQuery(anomaliesQuery(search.market));
  const market = markets.find((item) => item.market_id === search.market);
  const items = anomalies.data?.items ?? [];
  const selected = items.find((item) => item.id === search.anomaly);

  const select = (anomaly: Anomaly) => {
    const end = new Date(anomaly.end_time).getTime() + BARS_AFTER_ANOMALY * TIMEFRAME_SECONDS[timeframe] * 1000;
    void navigate({ search: { ...search, anomaly: anomaly.id, at: new Date(end).toISOString() } });
  };
  if (!market) return <Text>{t("chart.unknownMarket")}</Text>;

  return (
    <Stack maw={1400}>
      <Anchor component={Link} to="/market-data" size="sm">
        ← {t("chart.back")}
      </Anchor>
      <Title order={2}>
        {t("chart.title")}: {market.symbol} {t(`market.types.${market.market_type}`)}
      </Title>
      <Text c="dimmed">{t("chart.intro")}</Text>
      <Group>
        <SegmentedControl
          aria-label={t("chart.timeframe")}
          data={TIMEFRAMES}
          value={timeframe}
          onChange={(value) => void navigate({ search: { ...search, timeframe: value as Timeframe } })}
        />
      </Group>
      <Grid>
        <Grid.Col span={{ base: 12, md: 8, lg: 9 }}>
          <Paper withBorder p="sm" radius="md">
            <MarketChart
              marketId={market.market_id}
              timeframe={timeframe}
              at={search.at}
              isPerpetual={market.market_type === "perpetual"}
              anomalies={items}
              selected={selected}
            />
            {market.market_type === "perpetual" && (
              <Text size="xs" c="dimmed" mt="xs">
                {t("chart.funding")}
              </Text>
            )}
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
    </Stack>
  );
}
