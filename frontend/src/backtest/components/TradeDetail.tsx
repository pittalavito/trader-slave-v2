import { List, Paper, Stack, Table, Text, Title } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { formatAmount, formatDateTime } from "../../shared/format";
import { tradeEvents } from "../helpers/tradeMarkers";
import type { ReportResponse, TradeResponse } from "../models/backtestModels";

/** The chosen trade: the signal that opened it (its reason), its numbers and the events of its life. */
export function TradeDetail({ report, trade, number }: { report: ReportResponse; trade: TradeResponse | undefined; number: number }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  if (!trade) return <Text c="dimmed">{t("backtest.trades.pickHint")}</Text>;
  const market = report.markets.find((item) => item.id === trade.market_id);
  const strategy = report.strategies.find((item) => item.run_strategy_id === trade.run_strategy_id);
  const events = tradeEvents(report.trades, report.events, trade);
  const net = trade.net_pnl === null ? null : Number(trade.net_pnl);
  const rows: [string, string][] = [
    [t("backtest.trades.entry"), formatAmount(trade.entry_price, language)],
    [t("backtest.trades.stop"), formatAmount(trade.stop_price, language)],
    [
      t("backtest.trades.exit"),
      trade.exit_price === null
        ? "-"
        : `${formatAmount(trade.exit_price, language)} · ${t(`backtest.closeReasonType.${trade.close_reason ?? "signal"}`)}`,
    ],
    [
      t("backtest.trades.quantity"),
      `${formatAmount(trade.quantity, language)} · ${t("backtest.trades.leverageValue", { value: Number(trade.leverage) })}`,
    ],
    [t("backtest.trades.costs"), formatAmount(Number(trade.fees) + Number(trade.funding) + Number(trade.slippage), language)],
  ];

  return (
    <Stack gap="sm">
      <div>
        <Title order={4}>
          {t("backtest.trades.detailTitle", {
            number,
            direction: t(`backtest.directionType.${trade.direction}`),
            coin: market?.symbol.split("/")[0] ?? "",
          })}
        </Title>
        <Text size="sm" c="dimmed">
          {strategy ? `${strategy.strategy} ${strategy.timeframe} · ` : ""}
          {formatDateTime(trade.opened_at, language)} - {formatDateTime(trade.closed_at, language)}
        </Text>
      </div>
      <Paper p="sm" radius="md" bg="var(--mantine-color-default-hover)">
        <Text size="sm">
          <b>{t("backtest.trades.signal")}:</b> {trade.entry_reason}
        </Text>
      </Paper>
      <Table withRowBorders={false} verticalSpacing={4}>
        <Table.Tbody>
          {rows.map(([label, value]) => (
            <Table.Tr key={label}>
              <Table.Td c="dimmed" w={110}>
                {label}
              </Table.Td>
              <Table.Td>{value}</Table.Td>
            </Table.Tr>
          ))}
          <Table.Tr>
            <Table.Td c="dimmed">{t("backtest.trades.net")}</Table.Td>
            <Table.Td c={net === null ? undefined : net >= 0 ? "teal" : "red"} fw={600}>
              {formatAmount(net, language, true)}
            </Table.Td>
          </Table.Tr>
        </Table.Tbody>
      </Table>
      <Title order={5}>{t("backtest.trades.events")}</Title>
      <List type="ordered" size="sm" spacing={2}>
        {events.map((event) => (
          <List.Item key={event.id}>
            {formatDateTime(event.time, language)} {t(`backtest.eventType.${event.event_type}`)}: {event.reason}
          </List.Item>
        ))}
      </List>
    </Stack>
  );
}
