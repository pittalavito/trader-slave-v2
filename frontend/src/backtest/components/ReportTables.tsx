import { Paper, Select, Stack, Table, Text, Title } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import type { TFunction } from "i18next";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatAmount, formatDateTime, formatPercent } from "../../shared/format";
import { strategiesQuery } from "../api/backtestQueries";
import { tradeLabel, tradeNumbers } from "../helpers/tradeMarkers";
import type { EventResponse, ReportResponse, StrategySpecResponse } from "../models/backtestModels";

function marketName(report: ReportResponse, marketId: number | null): string {
  return report.markets.find((market) => market.id === marketId)?.symbol ?? "-";
}

function strategyName(report: ReportResponse, runStrategyId: number | null): string {
  const item = report.strategies.find((strategy) => strategy.run_strategy_id === runStrategyId);
  return item ? `${item.strategy} ${item.timeframe}` : "-";
}

/** The parameters a strategy ran with, e.g. "Stop loss 1.75% · Candele analizzate 72". */
function paramsText(params: Record<string, string>, spec: StrategySpecResponse | undefined, t: TFunction, language: string): string {
  return Object.entries(params)
    .map(([key, value]) => {
      const isFraction = spec?.params.find((param) => param.key === key)?.value_type === "fraction";
      const shown = isFraction ? formatPercent(value, language, false, 2) : value;
      return `${t(`backtest.params.${key}`, { defaultValue: key })} ${shown}`;
    })
    .join(" · ");
}

/** Each strategy on its own capital: result, drawdown, trades and costs, with the parameters it ran with. */
export function StrategiesTable({ report }: { report: ReportResponse }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const { data: specs = [] } = useQuery(strategiesQuery);
  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Title order={3}>{t("backtest.strategies.title")}</Title>
        <Table.ScrollContainer minWidth={760}>
          <Table striped>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("backtest.strategies.strategy")}</Table.Th>
                <Table.Th>{t("backtest.strategies.markets")}</Table.Th>
                <Table.Th ta="right">{t("backtest.kpi.return")}</Table.Th>
                <Table.Th ta="right">{t("backtest.kpi.drawdown")}</Table.Th>
                <Table.Th ta="right">{t("backtest.kpi.trades")}</Table.Th>
                <Table.Th ta="right">{t("backtest.strategies.winRate")}</Table.Th>
                <Table.Th ta="right">{t("backtest.kpi.profitFactor")}</Table.Th>
                <Table.Th ta="right">{t("backtest.strategies.costs")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {report.strategies.map((item) => {
                const metrics = item.metrics;
                const costs = Number(metrics.costs.fees) + Number(metrics.costs.funding) + Number(metrics.costs.slippage);
                return (
                  <Table.Tr key={item.run_strategy_id}>
                    <Table.Td>
                      <Text fw={600} size="sm">{`${item.strategy} ${item.timeframe}`}</Text>
                      <Text c="dimmed" size="xs">
                        {paramsText(
                          item.params,
                          specs.find((spec) => spec.name === item.strategy),
                          t,
                          language,
                        )}
                      </Text>
                    </Table.Td>
                    <Table.Td>{item.market_ids.map((id) => marketName(report, id)).join(", ")}</Table.Td>
                    <Table.Td ta="right" c={Number(metrics.total_return) >= 0 ? "teal" : "red"}>
                      {formatPercent(metrics.total_return, language)}
                    </Table.Td>
                    <Table.Td ta="right">{formatPercent(-Number(metrics.max_drawdown), language)}</Table.Td>
                    <Table.Td ta="right">{metrics.trades}</Table.Td>
                    <Table.Td ta="right">{formatPercent(metrics.win_rate, language, false)}</Table.Td>
                    <Table.Td ta="right">{formatAmount(metrics.profit_factor, language)}</Table.Td>
                    <Table.Td ta="right">{formatAmount(costs, language)}</Table.Td>
                  </Table.Tr>
                );
              })}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Stack>
    </Paper>
  );
}

type TradesProps = { report: ReportResponse; selectedId: number | undefined; onPick: (tradeId: number) => void };

/** Every trade of the run; a click opens it on the chart above. */
export function TradesTable({ report, selectedId, onPick }: TradesProps) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const numbers = tradeNumbers(report.trades);
  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Title order={3}>{t("backtest.trades.title", { count: report.trades.length })}</Title>
        {report.trades.length === 0 ? (
          <Text c="dimmed">{t("backtest.trades.empty")}</Text>
        ) : (
          <Table.ScrollContainer minWidth={900}>
            <Table striped highlightOnHover>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>#</Table.Th>
                  <Table.Th>{t("backtest.trades.opened")}</Table.Th>
                  <Table.Th>{t("backtest.trades.strategy")}</Table.Th>
                  <Table.Th>{t("backtest.trades.market")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.trades.entry")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.trades.exit")}</Table.Th>
                  <Table.Th>{t("backtest.trades.reason")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.trades.net")}</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {report.trades.map((trade) => {
                  const net = trade.net_pnl === null ? null : Number(trade.net_pnl);
                  return (
                    <Table.Tr
                      key={trade.id}
                      onClick={() => onPick(trade.id)}
                      style={{ cursor: "pointer" }}
                      bg={trade.id === selectedId ? "var(--mantine-primary-color-light)" : undefined}
                    >
                      <Table.Td fw={600}>{tradeLabel(trade, numbers.get(trade.id) ?? 0)}</Table.Td>
                      <Table.Td>{formatDateTime(trade.opened_at, language)}</Table.Td>
                      <Table.Td>{strategyName(report, trade.run_strategy_id)}</Table.Td>
                      <Table.Td>{marketName(report, trade.market_id)}</Table.Td>
                      <Table.Td ta="right">{formatAmount(trade.entry_price, language)}</Table.Td>
                      <Table.Td ta="right">{formatAmount(trade.exit_price, language)}</Table.Td>
                      <Table.Td>{trade.close_reason ? t(`backtest.closeReasonType.${trade.close_reason}`) : "-"}</Table.Td>
                      <Table.Td ta="right" c={net === null ? undefined : net >= 0 ? "teal" : "red"}>
                        {formatAmount(net, language, true)}
                      </Table.Td>
                    </Table.Tr>
                  );
                })}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
        )}
      </Stack>
    </Paper>
  );
}

const EVENT_TYPES: EventResponse["event_type"][] = [
  "signal",
  "entry_blocked",
  "order_sent",
  "order_filled",
  "order_expired",
  "order_to_market",
  "stop_hit",
  "stop_moved",
  "position_closed",
  "liquidation",
  "brake_triggered",
  "error",
];

/** The facts of the run log, filtered by event type. */
export function EventsTable({ report }: { report: ReportResponse }) {
  const { t, i18n } = useTranslation();
  const [eventType, setEventType] = useState<string>("all");
  const events = report.events.filter((event) => eventType === "all" || event.event_type === eventType);
  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Title order={3}>{t("backtest.events.title")}</Title>
        <Select
          aria-label={t("backtest.events.type")}
          data={[
            { value: "all", label: t("backtest.events.allTypes") },
            ...EVENT_TYPES.map((value) => ({ value, label: t(`backtest.eventType.${value}`) })),
          ]}
          value={eventType}
          onChange={(value) => setEventType(value ?? "all")}
          allowDeselect={false}
          maw={240}
        />
        {report.is_events_cut && (
          <Text size="sm" c="dimmed">
            {t("backtest.events.cut", { count: report.events.length })}
          </Text>
        )}
        <Table.ScrollContainer minWidth={760} mah={420}>
          <Table striped stickyHeader>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("backtest.events.time")}</Table.Th>
                <Table.Th>{t("backtest.events.type")}</Table.Th>
                <Table.Th>{t("backtest.trades.strategy")}</Table.Th>
                <Table.Th>{t("backtest.trades.market")}</Table.Th>
                <Table.Th>{t("backtest.events.reason")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {events.map((event) => (
                <Table.Tr key={event.id}>
                  <Table.Td>{formatDateTime(event.time, i18n.language)}</Table.Td>
                  <Table.Td>{t(`backtest.eventType.${event.event_type}`)}</Table.Td>
                  <Table.Td>{strategyName(report, event.run_strategy_id)}</Table.Td>
                  <Table.Td>{marketName(report, event.market_id)}</Table.Td>
                  <Table.Td>{event.reason}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      </Stack>
    </Paper>
  );
}
