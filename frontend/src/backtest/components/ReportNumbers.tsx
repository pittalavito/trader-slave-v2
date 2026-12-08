import { Alert, Paper, SimpleGrid, Stack, Text } from "@mantine/core";
import type { TFunction } from "i18next";
import { useTranslation } from "react-i18next";
import { formatAmount, formatDateTime, formatPercent } from "../../shared/format";
import type { MetricsResponse, ReportResponse } from "../models/backtestModels";

/** The main numbers of a finished run: the tiles, the notes on the data and the costs paid. */
export function ReportNumbers({ report, metrics }: { report: ReportResponse; metrics: MetricsResponse }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  return (
    <Stack gap="sm">
      <Kpis metrics={metrics} currency={report.run.currency} />
      <DataNotes report={report} />
      <Text size="sm" c="dimmed">
        {t("backtest.report.costs", {
          fees: formatAmount(metrics.costs.fees, language),
          funding: formatAmount(metrics.costs.funding, language),
          slippage: formatAmount(metrics.costs.slippage, language),
        })}
      </Text>
    </Stack>
  );
}

function Kpis({ metrics, currency }: { metrics: MetricsResponse; currency: string }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const total = Number(metrics.total_return);
  const items: { label: string; value: string; hint?: string; color?: string }[] = [
    {
      label: t("backtest.kpi.return"),
      value: formatPercent(total, language),
      hint: `${formatAmount(metrics.net_pnl, language, true)} ${currency}`,
      color: total >= 0 ? "teal" : "red",
    },
    { label: t("backtest.kpi.buyHold"), value: formatPercent(metrics.buy_hold_return, language), hint: t("backtest.kpi.buyHoldHint") },
    { label: t("backtest.kpi.drawdown"), value: formatPercent(-Number(metrics.max_drawdown), language), hint: recovery(metrics, t) },
    {
      label: t("backtest.kpi.trades"),
      value: String(metrics.trades),
      hint: t("backtest.kpi.winRate", { value: formatPercent(metrics.win_rate, language, false) }),
    },
    { label: t("backtest.kpi.profitFactor"), value: metrics.profit_factor === null ? "-" : formatAmount(metrics.profit_factor, language) },
    {
      label: t("backtest.kpi.averages"),
      value: `${formatAmount(metrics.average_win, language, true)} / ${formatAmount(metrics.average_loss, language, true)}`,
      hint: t("backtest.kpi.averagesHint"),
    },
    { label: t("backtest.kpi.liquidations"), value: String(metrics.liquidations) },
    { label: t("backtest.kpi.final"), value: `${formatAmount(metrics.final_equity, language)} ${currency}` },
  ];
  return (
    <SimpleGrid cols={{ base: 2, md: 4 }}>
      {items.map((item) => (
        <Paper key={item.label} withBorder p="sm" radius="md">
          <Text size="xs" c="dimmed">
            {item.label}
          </Text>
          <Text fw={700} size="lg" c={item.color}>
            {item.value}
          </Text>
          {item.hint && (
            <Text size="xs" c="dimmed">
              {item.hint}
            </Text>
          )}
        </Paper>
      ))}
    </SimpleGrid>
  );
}

function recovery(metrics: MetricsResponse, t: TFunction): string {
  if (metrics.longest_recovery_hours === null) return t("backtest.kpi.neverUnder");
  const days = Math.round(metrics.longest_recovery_hours / 24);
  return days >= 1
    ? t("backtest.kpi.recoveryDays", { count: days })
    : t("backtest.kpi.recoveryHours", { count: metrics.longest_recovery_hours });
}

/** What the report must say about the data: missing minutes per market, strategies that started late. */
function DataNotes({ report }: { report: ReportResponse }) {
  const { t, i18n } = useTranslation();
  const missing = report.markets
    .filter((market) => (report.missing_minutes[String(market.id)] ?? 0) > 0)
    .map((market) => t("backtest.notes.missing", { market: market.symbol, count: report.missing_minutes[String(market.id)] }));
  const late = report.strategies
    .filter((item) => item.first_cycle && report.run.period_start && item.first_cycle > report.run.period_start)
    .map((item) =>
      t("backtest.notes.late", { strategy: `${item.strategy} ${item.timeframe}`, time: formatDateTime(item.first_cycle, i18n.language) }),
    );
  const notes = [...missing, ...late];
  if (notes.length === 0) return null;
  return (
    <Alert color="blue" title={t("backtest.notes.title")}>
      {notes.join(" · ")}
    </Alert>
  );
}
