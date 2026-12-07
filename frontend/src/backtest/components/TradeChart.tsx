import { Button, Grid, Group, Paper, Select, Stack, Text, Title } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, unwrap } from "../../api/client";
import { TIMEFRAME_SECONDS, type Timeframe } from "../../market/models/chartModels";
import { tradeLabel, tradeMarkers, tradeNumbers, windowStart } from "../helpers/tradeMarkers";
import type { ReportResponse } from "../models/backtestModels";
import { TradeCandles } from "./TradeCandles";
import { TradeDetail } from "./TradeDetail";

const CANDLE_LIMIT = 1000;

type Props = { report: ReportResponse; selectedId: number | undefined; onSelect: (tradeId: number) => void };

/** Candles of one market with the trades on it: arrows at entries, dots at exits, entry and stop lines of the chosen trade. */
export function TradeChart({ report, selectedId, onSelect }: Props) {
  const { t, i18n } = useTranslation();
  const selected = report.trades.find((trade) => trade.id === selectedId);
  const [marketId, setMarketId] = useState<number | undefined>(selected?.market_id ?? report.markets[0]?.id);
  const [strategyId, setStrategyId] = useState<string>("all");
  const [timeframe, setTimeframe] = useState<Timeframe>(report.strategies[0]?.timeframe ?? "5m");
  useEffect(() => {
    if (selected) setMarketId(selected.market_id);
  }, [selected]);

  const step = TIMEFRAME_SECONDS[timeframe];
  const numbers = tradeNumbers(report.trades);
  const shown = report.trades.filter(
    (trade) => trade.market_id === marketId && (strategyId === "all" || String(trade.run_strategy_id) === strategyId),
  );
  const after = windowStart(selected?.market_id === marketId ? selected : undefined, report.run.period_start ?? "", step);
  const candles = useQuery({
    queryKey: ["backtest", "candles", marketId, timeframe, after],
    queryFn: () =>
      unwrap(
        api.GET("/market/{market_id}/candles", {
          params: { path: { market_id: marketId ?? 0 }, query: { timeframe, after, limit: CANDLE_LIMIT } },
        }),
      ),
    enabled: marketId !== undefined,
  });
  const strategyName = (id: number) => {
    const item = report.strategies.find((strategy) => strategy.run_strategy_id === id);
    return item ? `${item.strategy} ${item.timeframe}` : "";
  };

  return (
    <Paper withBorder p="md" radius="md">
      <Stack>
        <Group justify="space-between">
          <Title order={3}>{t("backtest.trades.chartTitle")}</Title>
          <Group gap="xs">
            <Select
              aria-label={t("backtest.trades.market")}
              data={report.markets.map((market) => ({
                value: String(market.id),
                label: `${market.symbol} ${t(`market.types.${market.market_type}`)}`,
              }))}
              value={marketId === undefined ? null : String(marketId)}
              onChange={(value) => setMarketId(value === null ? undefined : Number(value))}
              allowDeselect={false}
              w={210}
            />
            <Select
              aria-label={t("backtest.trades.timeframe")}
              data={Object.keys(TIMEFRAME_SECONDS)}
              value={timeframe}
              onChange={(value) => setTimeframe((value ?? "5m") as Timeframe)}
              allowDeselect={false}
              w={90}
            />
            <Select
              aria-label={t("backtest.trades.strategy")}
              data={[
                { value: "all", label: t("backtest.trades.allStrategies") },
                ...report.strategies.map((item) => ({ value: String(item.run_strategy_id), label: `${item.strategy} ${item.timeframe}` })),
              ]}
              value={strategyId}
              onChange={(value) => setStrategyId(value ?? "all")}
              allowDeselect={false}
              w={180}
            />
          </Group>
        </Group>
        <Grid>
          <Grid.Col span={{ base: 12, lg: 8 }}>
            <Stack gap="xs">
              <TradeCandles
                candles={candles.data ?? []}
                step={step}
                markers={tradeMarkers(shown, numbers, step)}
                selected={selected?.market_id === marketId ? selected : undefined}
                onPick={onSelect}
                language={i18n.language}
                lineLabels={{ entry: t("backtest.trades.entryLine"), stop: t("backtest.trades.stopLine") }}
              />
              <Group gap="xs">
                {shown.length === 0 && <Text c="dimmed">{t("backtest.trades.noneOnMarket")}</Text>}
                {shown.slice(0, 60).map((trade) => (
                  <Button
                    key={trade.id}
                    size="compact-sm"
                    radius="xl"
                    variant={trade.id === selectedId ? "filled" : "default"}
                    onClick={() => onSelect(trade.id)}
                  >
                    {tradeLabel(trade, numbers.get(trade.id) ?? 0)} {strategyName(trade.run_strategy_id)}
                  </Button>
                ))}
              </Group>
              <Text size="sm" c="dimmed">
                {t("backtest.trades.chartHint")}
              </Text>
            </Stack>
          </Grid.Col>
          <Grid.Col span={{ base: 12, lg: 4 }}>
            <TradeDetail report={report} trade={selected} number={selected ? (numbers.get(selected.id) ?? 0) : 0} />
          </Grid.Col>
        </Grid>
      </Stack>
    </Paper>
  );
}
