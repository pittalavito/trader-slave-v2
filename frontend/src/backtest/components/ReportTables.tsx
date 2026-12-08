import { Select, Stack, Table, Text } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatAmount, formatDateTime, formatPercent } from "../../shared/format";
import { strategiesQuery } from "../api/backtestQueries";
import { marketName, paramsText, strategyName } from "../helpers/reportNames";
import type { EventResponse, ReportResponse } from "../models/backtestModels";

/** Each strategy on its own capital: result, drawdown, trades and costs, with the parameters it ran with. */
export function StrategiesTable({ report }: { report: ReportResponse }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const { data: specs = [] } = useQuery(strategiesQuery);
  return (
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
    <Stack gap="xs">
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
  );
}
