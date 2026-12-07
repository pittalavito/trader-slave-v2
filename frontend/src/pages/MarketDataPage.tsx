import { Badge, Stack, Tabs, Text, Title } from "@mantine/core";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { importsQuery, summaryQuery } from "../market/api/marketQueries";
import { ChartTab } from "../market/components/ChartTab";
import { ImportsTab } from "../market/components/ImportsTab";
import { MarketSettings } from "../market/components/MarketSettings";
import { MarketsTab } from "../market/components/MarketsTab";
import { anomaliesToReview, isActive } from "../market/helpers/importFlow";
import { MARKET_TABS, type MarketSearch, type MarketTab } from "../market/helpers/marketSearch";

/** Admin page of the market history: four tabs, the open one kept in the address with filters and chart position. */
export function MarketDataPage({ search }: { search: MarketSearch }) {
  const { t } = useTranslation();
  const navigate = useNavigate({ from: "/market-data" });
  const { data: jobs } = useSuspenseQuery(importsQuery);
  const activeCount = jobs.filter(isActive).length;
  const { data: markets } = useSuspenseQuery(summaryQuery(activeCount > 0));
  const toReview = markets.filter((market) => !market.locked_until).reduce((sum, market) => sum + anomaliesToReview(market), 0);
  const tab = search.tab ?? "markets";
  const counts: Partial<Record<MarketTab, { value: number; color: string }>> = {
    imports: { value: activeCount, color: "blue" },
    chart: { value: toReview, color: "orange" },
  };
  const onSearch = (change: Partial<MarketSearch>) => void navigate({ search: (previous) => ({ ...previous, ...change }), replace: true });

  return (
    <Stack maw={1400}>
      <Title order={2}>{t("market.title")}</Title>
      <Text c="dimmed">{t("market.intro")}</Text>
      <Tabs
        value={tab}
        onChange={(value) => void navigate({ search: (previous) => ({ ...previous, tab: value as MarketTab }) })}
        keepMounted={false}
      >
        <Tabs.List mb="md">
          {MARKET_TABS.map((key) => {
            const count = counts[key];
            return (
              <Tabs.Tab
                key={key}
                value={key}
                rightSection={
                  count && count.value > 0 ? (
                    <Badge size="sm" circle color={count.color} variant="light">
                      {count.value}
                    </Badge>
                  ) : undefined
                }
              >
                {t(`market.tabs.${key}`)}
              </Tabs.Tab>
            );
          })}
        </Tabs.List>
        <Tabs.Panel value="markets">
          <MarketsTab markets={markets} jobs={jobs} search={search} onSearch={onSearch} />
        </Tabs.Panel>
        <Tabs.Panel value="imports">
          <ImportsTab markets={markets} jobs={jobs} />
        </Tabs.Panel>
        <Tabs.Panel value="chart">
          <ChartTab markets={markets} search={search} onSearch={onSearch} />
        </Tabs.Panel>
        <Tabs.Panel value="settings">
          <MarketSettings markets={markets} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
