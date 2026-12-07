import { Table, Text, Title } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { formatDateTime, formatNumber } from "../../shared/format";
import { describeRequest } from "../helpers/importFlow";
import type { ImportJobResponse } from "../models/marketModels";
import { StatusBadge } from "./ActiveImport";

/** The last imports with their outcome: what was asked, when, how many candles, errors. */
export function RecentImports({ jobs }: { jobs: ImportJobResponse[] }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  return (
    <>
      <Title order={3}>{t("market.recent.title")}</Title>
      {jobs.length === 0 ? (
        <Text c="dimmed">{t("market.recent.empty")}</Text>
      ) : (
        <Table.ScrollContainer minWidth={640}>
          <Table striped>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("market.recent.created")}</Table.Th>
                <Table.Th>{t("market.recent.request")}</Table.Th>
                <Table.Th>{t("market.recent.status")}</Table.Th>
                <Table.Th ta="right">{t("market.recent.candles")}</Table.Th>
                <Table.Th ta="right">{t("market.recent.anomalies")}</Table.Th>
                <Table.Th>{t("market.recent.finished")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {jobs.map((job) => (
                <Table.Tr key={job.id}>
                  <Table.Td>{formatDateTime(job.created_at, language)}</Table.Td>
                  <Table.Td>
                    {describeRequest(job, t, language)}
                    {job.error && job.status === "failed" && (
                      <Text size="xs" c="red">
                        {job.error}
                      </Text>
                    )}
                  </Table.Td>
                  <Table.Td>
                    <StatusBadge job={job} />
                  </Table.Td>
                  <Table.Td ta="right">{formatNumber(job.candles_written, language)}</Table.Td>
                  <Table.Td ta="right">{job.anomalies_found === null ? "-" : formatNumber(job.anomalies_found, language)}</Table.Td>
                  <Table.Td>{formatDateTime(job.finished_at, language)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}
    </>
  );
}
