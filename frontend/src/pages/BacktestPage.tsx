import { Badge, Stack, Tabs, Text, Title } from "@mantine/core";
import { useQuery, useSuspenseQuery } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { reportQuery, runsQuery, strategiesQuery } from "../backtest/api/backtestQueries";
import { LaunchForm } from "../backtest/components/LaunchForm";
import { ReportView } from "../backtest/components/ReportView";
import { RunsTab } from "../backtest/components/RunsTab";
import type { BacktestSearch, BacktestTab } from "../backtest/helpers/backtestSearch";
import { isRunActive } from "../backtest/helpers/runStatus";
import { profilesQuery } from "../costProfiles/api/costProfileQueries";
import { summaryQuery } from "../market/api/marketQueries";

/** Admin page of the backtests: the runs with their report, and the form of a new one. Tab, report and trade live in the address. */
export function BacktestPage({ search }: { search: BacktestSearch }) {
  const { t } = useTranslation();
  const navigate = useNavigate({ from: "/backtest" });
  const { data: runs } = useSuspenseQuery(runsQuery);
  const tab = search.tab ?? "runs";
  const activeCount = runs.filter(isRunActive).length;
  const go = (change: Partial<BacktestSearch>) => void navigate({ search: (previous) => ({ ...previous, ...change }) });

  return (
    <Stack maw={1400}>
      <Title order={2}>{t("backtest.title")}</Title>
      <Text c="dimmed">{t("backtest.intro")}</Text>
      <Tabs value={tab} onChange={(value) => go({ tab: value as BacktestTab })} keepMounted={false}>
        <Tabs.List mb="md">
          <Tabs.Tab
            value="runs"
            rightSection={
              activeCount > 0 ? (
                <Badge size="sm" variant="light">
                  {t("backtest.tabs.active", { count: activeCount })}
                </Badge>
              ) : undefined
            }
          >
            {t("backtest.tabs.runs")}
          </Tabs.Tab>
          <Tabs.Tab value="new">{t("backtest.tabs.new")}</Tabs.Tab>
        </Tabs.List>
        <Tabs.Panel value="runs">
          {search.run === undefined ? (
            <RunsTab runs={runs} onOpen={(run) => go({ run, trade: undefined })} />
          ) : (
            <OpenReport runId={search.run} tradeId={search.trade} onChange={go} />
          )}
        </Tabs.Panel>
        <Tabs.Panel value="new">
          <NewBacktest onLaunched={(run) => go({ tab: "runs", run, trade: undefined })} />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}

function OpenReport({
  runId,
  tradeId,
  onChange,
}: {
  runId: number;
  tradeId?: number;
  onChange: (change: Partial<BacktestSearch>) => void;
}) {
  const { t } = useTranslation();
  const report = useQuery(reportQuery(runId));
  if (report.isError) return <Text c="red">{t("backtest.report.missing")}</Text>;
  if (!report.data) return <Text c="dimmed">{t("backtest.report.loading")}</Text>;
  return (
    <ReportView
      report={report.data}
      tradeId={tradeId}
      onTrade={(trade) => onChange({ trade })}
      onBack={() => onChange({ run: undefined, trade: undefined })}
    />
  );
}

function NewBacktest({ onLaunched }: { onLaunched: (runId: number) => void }) {
  const { data: profiles } = useSuspenseQuery(profilesQuery);
  const { data: strategies } = useSuspenseQuery(strategiesQuery);
  const { data: markets } = useSuspenseQuery(summaryQuery(false));
  return <LaunchForm profiles={profiles} strategies={strategies} markets={markets} onLaunched={onLaunched} />;
}
