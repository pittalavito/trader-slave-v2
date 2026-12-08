import { Alert, Button, Group, Modal, SimpleGrid, Stack, Table, Text, TextInput } from "@mantine/core";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { errorText } from "../../shared/errors";
import { formatAmount, formatDate, formatPercent } from "../../shared/format";
import { strategiesQuery, useRerunBacktest } from "../api/backtestQueries";
import { marketName, paramsText } from "../helpers/reportNames";
import type { ReportResponse, RunConfigResponse } from "../models/backtestModels";

type Props = { report: ReportResponse; onOpenRun: (runId: number) => void; onEdit: () => void };

/** The settings the run really used, with the two ways to launch it again: the same, or changing something in the form. */
export function RunConfigCard({ report, onOpenRun, onEdit }: Props) {
  const { t } = useTranslation();
  const [isAsking, setIsAsking] = useState(false);
  const { config } = report;
  return (
    <Stack gap="sm">
      <RunFacts config={config} />
      <StrategyRows report={report} />
      {config.cost_profile_id === null && <Alert color="yellow">{t("backtest.config.profileGone")}</Alert>}
      <Group>
        <Button onClick={() => setIsAsking(true)}>{t("backtest.config.rerun")}</Button>
        <Button variant="default" onClick={onEdit}>
          {t("backtest.config.edit")}
        </Button>
      </Group>
      <Text size="xs" c="dimmed">
        {t("backtest.config.hint")}
      </Text>
      {isAsking && <RerunModal report={report} onClose={() => setIsAsking(false)} onOpenRun={onOpenRun} />}
    </Stack>
  );
}

/** Run-wide settings: period, capital, costs and the portfolio brakes. */
function RunFacts({ config }: { config: RunConfigResponse }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const facts: [string, string][] = [
    [t("backtest.config.period"), `${formatDate(config.period_start, language)} - ${formatDate(config.period_end, language)}`],
    [t("backtest.form.capital"), `${formatAmount(config.starting_capital, language)} ${config.currency}`],
    [
      t("backtest.form.profile"),
      t("backtest.config.costs", {
        name: config.cost_profile_name,
        maker: formatPercent(config.maker_fee, language, false, 3),
        taker: formatPercent(config.taker_fee, language, false, 3),
        slippage: formatPercent(config.default_slippage, language, false, 3),
      }),
    ],
    [t("backtest.form.slippage"), `x${Number(config.slippage_multiplier)}`],
    [t("backtest.form.portfolioBrake"), formatPercent(config.daily_loss_limit, language, false)],
    [t("backtest.form.maxPositions"), config.max_open_positions === null ? "-" : String(config.max_open_positions)],
    [t("backtest.config.leverageCap"), `${Number(config.leverage_cap)}x`],
    [t("backtest.config.codeVersion"), config.code_version],
  ];
  return (
    <SimpleGrid cols={{ base: 1, sm: 2, md: 4 }} spacing="xs">
      {facts.map(([label, value]) => (
        <div key={label}>
          <Text size="xs" c="dimmed">
            {label}
          </Text>
          <Text size="sm">{value}</Text>
        </div>
      ))}
    </SimpleGrid>
  );
}

/** Each strategy as it ran: share, risk, leverage, brake, markets and every parameter. */
function StrategyRows({ report }: { report: ReportResponse }) {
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
            <Table.Th ta="right">{t("backtest.form.share")}</Table.Th>
            <Table.Th ta="right">{t("backtest.form.risk")}</Table.Th>
            <Table.Th ta="right">{t("backtest.form.leverage")}</Table.Th>
            <Table.Th ta="right">{t("backtest.form.brake")}</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {report.config.strategies.map((item, index) => (
            <Table.Tr key={`${item.strategy}-${index.toString()}`}>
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
              <Table.Td ta="right">{formatPercent(item.capital_share, language, false)}</Table.Td>
              <Table.Td ta="right">{formatPercent(item.risk_per_trade, language, false, 2)}</Table.Td>
              <Table.Td ta="right">{`${Number(item.leverage)}x`}</Table.Td>
              <Table.Td ta="right">{formatPercent(item.daily_loss_limit, language, false)}</Table.Td>
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Table.ScrollContainer>
  );
}

type ModalProps = { report: ReportResponse; onClose: () => void; onOpenRun: (runId: number) => void };

/** Asks the name of the new run, then launches it with the same settings and opens it. */
function RerunModal({ report, onClose, onOpenRun }: ModalProps) {
  const { t } = useTranslation();
  const rerun = useRerunBacktest();
  const [name, setName] = useState(t("backtest.config.copyName", { name: report.run.name }));
  const error = errorText(rerun.error, t, "backtest");
  const confirm = () => rerun.mutate({ runId: report.run.id, name: name.trim() }, { onSuccess: (created) => onOpenRun(created.id) });
  return (
    <Modal opened onClose={onClose} title={t("backtest.config.rerunTitle")} centered>
      <Stack>
        <Text size="sm">{t("backtest.config.rerunMessage")}</Text>
        <TextInput label={t("backtest.form.name")} value={name} onChange={(e) => setName(e.currentTarget.value)} required />
        {error && <Alert color="red">{error}</Alert>}
        <Group justify="flex-end">
          <Button variant="default" onClick={onClose}>
            {t("confirm.cancel")}
          </Button>
          <Button loading={rerun.isPending} disabled={name.trim() === ""} onClick={confirm}>
            {t("backtest.config.rerun")}
          </Button>
        </Group>
      </Stack>
    </Modal>
  );
}
