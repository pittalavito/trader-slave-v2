import { Accordion, Alert, Anchor, Button, Group, Stack, Text, Title } from "@mantine/core";
import { type ReactNode, useState } from "react";
import { useTranslation } from "react-i18next";
import { formatAmount, formatDate, formatDateTime } from "../../shared/format";
import { lastDay } from "../helpers/runStatus";
import type { ReportResponse } from "../models/backtestModels";
import { EquityChart } from "./EquityChart";
import { ReportBreakdown } from "./ReportBreakdown";
import { ReportNumbers } from "./ReportNumbers";
import { EventsTable, StrategiesTable } from "./ReportTables";
import { RunConfigCard } from "./RunConfigCard";
import { RunStatusBadge } from "./RunsTab";
import { TradeChart } from "./TradeChart";
import { TradesTable } from "./TradesTable";

/** What the report can ask the page: pick a trade, go back, open another run, copy this one in the form. */
export type ReportActions = {
  onTrade: (tradeId: number) => void;
  onBack: () => void;
  onOpenRun: (runId: number) => void;
  onEdit: () => void;
};

type Props = { report: ReportResponse; tradeId: number | undefined; actions: ReportActions };

/** The sections open when a report opens: the main numbers and the settings of the run. */
export const OPEN_SECTIONS = ["numbers", "config"];

/** Report of one backtest, recomputed by the backend every time it opens. Every section folds; only a few start open. */
export function ReportView({ report, tradeId, actions }: Props) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const { run, metrics } = report;
  const [opened, setOpened] = useState<string[]>(OPEN_SECTIONS);
  const pickTrade = (id: number) => {
    actions.onTrade(id);
    setOpened((previous) => (previous.includes("chart") ? previous : [...previous, "chart"]));
    document.getElementById("trade-chart-card")?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
  const section = (value: string, title: ReactNode, body: ReactNode) => (
    <Accordion.Item value={value} id={value === "chart" ? "trade-chart-card" : undefined}>
      <Accordion.Control>
        <Title order={4}>{title}</Title>
      </Accordion.Control>
      <Accordion.Panel>{opened.includes(value) && body}</Accordion.Panel>
    </Accordion.Item>
  );

  return (
    <Stack>
      <Group justify="space-between" align="flex-start">
        <Stack gap={2}>
          <Anchor component="button" type="button" size="sm" onClick={actions.onBack} style={{ alignSelf: "flex-start" }}>
            {t("backtest.report.back")}
          </Anchor>
          <Group gap="xs">
            <Title order={3}>{run.name}</Title>
            <RunStatusBadge run={run} />
          </Group>
          <Text size="sm" c="dimmed">
            {formatDate(run.period_start, language)} - {formatDate(lastDay(run.period_end), language)} · {run.strategies.join(", ")} ·{" "}
            {t("backtest.report.capital", { value: formatAmount(run.starting_capital, language), currency: run.currency })}
            {Number(run.slippage_multiplier) !== 1 && ` · ${t("backtest.runs.slippage", { value: run.slippage_multiplier })}`}
          </Text>
        </Stack>
        <Button variant="default" size="xs" onClick={actions.onBack}>
          {t("backtest.report.close")}
        </Button>
      </Group>
      {run.error && <Alert color={run.status === "failed" ? "red" : "yellow"}>{run.error}</Alert>}
      {!metrics && <Text c="dimmed">{t("backtest.report.notReady", { label: run.progress_label ?? "" })}</Text>}
      <Accordion multiple variant="separated" radius="md" value={opened} onChange={setOpened}>
        {metrics && section("numbers", t("backtest.sections.numbers"), <ReportNumbers report={report} metrics={metrics} />)}
        {section(
          "config",
          t("backtest.config.title"),
          <RunConfigCard report={report} onOpenRun={actions.onOpenRun} onEdit={actions.onEdit} />,
        )}
        {metrics && (
          <>
            {section(
              "equity",
              t("backtest.report.equityTitle"),
              <Stack gap="xs">
                <Text size="sm" c="dimmed">
                  {t("backtest.report.equityHint")}
                </Text>
                <EquityChart points={report.equity} language={language} />
              </Stack>,
            )}
            {section(
              "chart",
              t("backtest.trades.chartTitle"),
              <TradeChart report={report} selectedId={tradeId} onSelect={actions.onTrade} />,
            )}
            {section("strategies", t("backtest.strategies.title"), <StrategiesTable report={report} />)}
            {section("breakdown", t("backtest.sections.breakdown"), <ReportBreakdown report={report} />)}
            {section(
              "trades",
              t("backtest.trades.title", { count: report.trades.length }),
              <TradesTable report={report} selectedId={tradeId} onPick={pickTrade} />,
            )}
            {section("events", t("backtest.events.title"), <EventsTable report={report} />)}
          </>
        )}
      </Accordion>
      {metrics && (
        <Text size="xs" c="dimmed">
          {t("backtest.report.footer", { ended: formatDateTime(run.ended_at, language) })}
        </Text>
      )}
    </Stack>
  );
}
