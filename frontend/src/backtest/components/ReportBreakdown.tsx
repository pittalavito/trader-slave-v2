import { Paper, SimpleGrid, Stack, Table, Text, Title } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { formatAmount, formatNumber, formatPercent } from "../../shared/format";
import type { ReportResponse } from "../models/backtestModels";

/** Why trades closed and why entries did not start: the two tables that explain a strategy result. */
export function ReportBreakdown({ report }: { report: ReportResponse }) {
  return (
    <SimpleGrid cols={{ base: 1, md: 2 }}>
      <CloseReasonsTable report={report} />
      <BlockedReasonsTable report={report} />
    </SimpleGrid>
  );
}

function CloseReasonsTable({ report }: { report: ReportResponse }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Title order={3}>{t("backtest.breakdown.closeTitle")}</Title>
        <Text size="sm" c="dimmed">
          {t("backtest.breakdown.closeHint")}
        </Text>
        {report.close_reasons.length === 0 ? (
          <Text c="dimmed">{t("backtest.trades.empty")}</Text>
        ) : (
          <Table.ScrollContainer minWidth={420}>
            <Table striped>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>{t("backtest.breakdown.reason")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.kpi.trades")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.strategies.winRate")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.breakdown.net")}</Table.Th>
                  <Table.Th ta="right">{t("backtest.breakdown.move")}</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {report.close_reasons.map((row) => (
                  <Table.Tr key={row.close_reason}>
                    <Table.Td>{t(`backtest.closeReasonType.${row.close_reason}`)}</Table.Td>
                    <Table.Td ta="right">{row.trades}</Table.Td>
                    <Table.Td ta="right">{formatPercent(row.wins / row.trades, language, false)}</Table.Td>
                    <Table.Td ta="right" c={Number(row.net_pnl) >= 0 ? "teal" : "red"}>
                      {formatAmount(row.net_pnl, language, true)}
                    </Table.Td>
                    <Table.Td ta="right">{formatPercent(row.average_move, language, true, 2)}</Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          </Table.ScrollContainer>
        )}
      </Stack>
    </Paper>
  );
}

function BlockedReasonsTable({ report }: { report: ReportResponse }) {
  const { t, i18n } = useTranslation();
  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Title order={3}>{t("backtest.breakdown.blockedTitle")}</Title>
        <Text size="sm" c="dimmed">
          {t("backtest.breakdown.blockedHint")}
        </Text>
        {report.blocked_reasons.length === 0 ? (
          <Text c="dimmed">{t("backtest.breakdown.noBlocked")}</Text>
        ) : (
          <Table striped>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("backtest.breakdown.reason")}</Table.Th>
                <Table.Th ta="right">{t("backtest.breakdown.count")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {report.blocked_reasons.map((row) => (
                <Table.Tr key={row.reason}>
                  <Table.Td>{row.reason}</Table.Td>
                  <Table.Td ta="right">{formatNumber(row.count, i18n.language)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        )}
      </Stack>
    </Paper>
  );
}
