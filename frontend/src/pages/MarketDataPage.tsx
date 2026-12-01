import { Stack, Text, Title } from "@mantine/core";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { ActiveImport } from "../market/ActiveImport";
import { ImportForm } from "../market/ImportForm";
import { importsQuery, isActive, summaryQuery } from "../market/queries";
import { RecentImports } from "../market/RecentImports";
import { SummaryTable } from "../market/SummaryTable";

/** Admin page: load the market history from Binance and see what is stored. */
export function MarketDataPage() {
  const { t } = useTranslation();
  const { data: jobs } = useSuspenseQuery(importsQuery);
  const active = jobs.filter(isActive).reverse(); // oldest first: the running one, then the queue
  const { data: markets } = useSuspenseQuery(summaryQuery(active.length > 0));

  return (
    <Stack maw={1100}>
      <Title order={2}>{t("market.title")}</Title>
      <Text c="dimmed">{t("market.intro")}</Text>
      <ImportForm />
      {active.map((job) => (
        <ActiveImport key={job.id} job={job} />
      ))}
      <SummaryTable markets={markets} />
      <RecentImports jobs={jobs} />
    </Stack>
  );
}
