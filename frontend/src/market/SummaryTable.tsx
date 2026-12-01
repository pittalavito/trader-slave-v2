import { Table, Text, Title } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { formatDate, formatDateTime, formatNumber } from "./format";
import type { MarketSummary } from "./queries";

/** What is stored for each market: period, candles, gaps and suspicious candles still to review. */
export function SummaryTable({ markets }: { markets: MarketSummary[] }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  return (
    <>
      <Title order={3}>{t("market.summary.title")}</Title>
      {markets.length === 0 ? (
        <Text c="dimmed">{t("market.summary.empty")}</Text>
      ) : (
        <Table.ScrollContainer minWidth={640}>
          <Table striped>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("market.summary.market")}</Table.Th>
                <Table.Th>{t("market.summary.source")}</Table.Th>
                <Table.Th>{t("market.summary.period")}</Table.Th>
                <Table.Th ta="right">{t("market.summary.candles")}</Table.Th>
                <Table.Th ta="right">{t("market.summary.gaps")}</Table.Th>
                <Table.Th ta="right">{t("market.summary.suspicious")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {markets.map((market) => (
                <Table.Tr key={market.market_id}>
                  <Table.Td>
                    {market.symbol} {t(`market.types.${market.market_type}`)}
                  </Table.Td>
                  <Table.Td>{market.source}</Table.Td>
                  <Table.Td>
                    {market.first_time ? `${formatDate(market.first_time, language)} → ${formatDateTime(market.last_time, language)}` : "-"}
                  </Table.Td>
                  <Table.Td ta="right">{formatNumber(market.candles, language)}</Table.Td>
                  <Table.Td ta="right">{formatNumber(market.gaps_to_review, language)}</Table.Td>
                  <Table.Td ta="right">{formatNumber(market.suspicious_to_review, language)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}
    </>
  );
}
