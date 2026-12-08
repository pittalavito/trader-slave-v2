import { Group, Pagination, Select, Stack, Table, Text } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatAmount, formatDateTime } from "../../shared/format";
import { marketName, strategyName } from "../helpers/reportNames";
import { tradeLabel, tradeNumbers } from "../helpers/tradeMarkers";
import type { ReportResponse, TradeResponse } from "../models/backtestModels";

export const PAGE_SIZES = ["25", "50", "100"] as const;

type TradesProps = { report: ReportResponse; selectedId: number | undefined; onPick: (tradeId: number) => void };

/** The trades of the run, newest first, one page at a time; a click opens the trade on the chart. */
export function TradesTable({ report, selectedId, onPick }: TradesProps) {
  const { t } = useTranslation();
  const [pageSize, setPageSize] = useState<string>(PAGE_SIZES[0]);
  const [page, setPage] = useState(1);
  if (report.trades.length === 0) return <Text c="dimmed">{t("backtest.trades.empty")}</Text>;

  const size = Number(pageSize);
  const numbers = tradeNumbers(report.trades);
  const newest = [...report.trades].sort((a, b) => b.opened_at.localeCompare(a.opened_at));
  const pages = Math.ceil(newest.length / size);
  const current = Math.min(page, pages);
  const shown = newest.slice((current - 1) * size, current * size);
  return (
    <Stack gap="xs">
      <Group justify="space-between">
        <Text size="sm" c="dimmed">
          {t("backtest.trades.pageInfo", { from: (current - 1) * size + 1, to: (current - 1) * size + shown.length, total: newest.length })}
        </Text>
        <Select
          aria-label={t("backtest.trades.pageSize")}
          data={PAGE_SIZES.map((value) => ({ value, label: t("backtest.trades.perPage", { count: Number(value) }) }))}
          value={pageSize}
          onChange={(value) => {
            setPageSize(value ?? PAGE_SIZES[0]);
            setPage(1);
          }}
          allowDeselect={false}
          w={150}
        />
      </Group>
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
            {shown.map((trade) => (
              <TradeRow
                key={trade.id}
                trade={trade}
                report={report}
                label={tradeLabel(trade, numbers.get(trade.id) ?? 0)}
                row={{ isSelected: trade.id === selectedId, onPick }}
              />
            ))}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
      {pages > 1 && <Pagination total={pages} value={current} onChange={setPage} size="sm" />}
    </Stack>
  );
}

type RowProps = {
  trade: TradeResponse;
  report: ReportResponse;
  label: string;
  row: { isSelected: boolean; onPick: (tradeId: number) => void };
};

function TradeRow({ trade, report, label, row }: RowProps) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const net = trade.net_pnl === null ? null : Number(trade.net_pnl);
  return (
    <Table.Tr
      onClick={() => row.onPick(trade.id)}
      style={{ cursor: "pointer" }}
      bg={row.isSelected ? "var(--mantine-primary-color-light)" : undefined}
    >
      <Table.Td fw={600}>{label}</Table.Td>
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
}
