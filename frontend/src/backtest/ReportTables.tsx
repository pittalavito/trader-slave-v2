import { Paper, Select, Stack, Table, Text, Title } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatDateTime } from "../shared/format";
import { formatAmount, formatPercent } from "./labels";
import type { EngineEvent, Report } from "./queries";
import { tradeLabel, tradeNumbers } from "./tradeData";

function marketName(report: Report, marketId: number | null): string {
  return report.markets.find((market) => market.id === marketId)?.symbol ?? "-";
}

function strategyName(report: Report, runStrategyId: number | null): string {
  const item = report.strategies.find((strategy) => strategy.run_strategy_id === runStrategyId);
  return item ? `${item.strategy} ${item.timeframe}` : "-";
}

/** Each strategy on its own capital: result, drawdown, trades and costs. */
export function StrategiesTable({ report }: { report: Report }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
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
                    <Table.Td fw={600}>{`${item.strategy} ${item.timeframe}`}</Table.Td>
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

type TradesProps = { report: Report; selectedId: number | undefined; onPick: (tradeId: number) => void };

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
                      <Table.Td>{trade.close_reason ? t(`backtest.close.${trade.close_reason}`) : "-"}</Table.Td>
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

const EVENT_KINDS: EngineEvent["event_type"][] = [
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

/** The facts of the run log, filtered by kind. */
export function EventsTable({ report }: { report: Report }) {
  const { t, i18n } = useTranslation();
  const [kind, setKind] = useState<string>("all");
  const events = report.events.filter((event) => kind === "all" || event.event_type === kind);
  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Title order={3}>{t("backtest.events.title")}</Title>
        <Select
          aria-label={t("backtest.events.kind")}
          data={[
            { value: "all", label: t("backtest.events.allKinds") },
            ...EVENT_KINDS.map((value) => ({ value, label: t(`backtest.events.kinds.${value}`) })),
          ]}
          value={kind}
          onChange={(value) => setKind(value ?? "all")}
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
                <Table.Th>{t("backtest.events.kind")}</Table.Th>
                <Table.Th>{t("backtest.trades.strategy")}</Table.Th>
                <Table.Th>{t("backtest.trades.market")}</Table.Th>
                <Table.Th>{t("backtest.events.reason")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {events.map((event) => (
                <Table.Tr key={event.id}>
                  <Table.Td>{formatDateTime(event.time, i18n.language)}</Table.Td>
                  <Table.Td>{t(`backtest.events.kinds.${event.event_type}`)}</Table.Td>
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
