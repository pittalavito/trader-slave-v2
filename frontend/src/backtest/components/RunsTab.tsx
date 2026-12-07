import { Alert, Anchor, Badge, Button, Group, Progress, Stack, Table, Text } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { formatDate, formatDateTime, formatPercent } from "../../shared/format";
import { useDeleteBacktest, useStopBacktest } from "../api/backtestQueries";
import { isRunActive, lastDay, runReturn } from "../helpers/runStatus";
import type { RunResponse } from "../models/backtestModels";

const STATUS_COLORS: Record<RunResponse["status"], string> = {
  queued: "gray",
  running: "blue",
  finished: "green",
  failed: "red",
  stopped: "orange",
};

export function RunStatusBadge({ run }: { run: RunResponse }) {
  const { t } = useTranslation();
  return (
    <Badge color={STATUS_COLORS[run.status]} variant="light">
      {t(`backtest.status.${run.status}`)}
    </Badge>
  );
}

/** Every backtest, newest first: status, period, result, and the progress of the one running. */
export function RunsTab({ runs, onOpen }: { runs: RunResponse[]; onOpen: (runId: number) => void }) {
  const { t, i18n } = useTranslation();
  const language = i18n.language;
  const stop = useStopBacktest();
  const remove = useDeleteBacktest();
  const error = errorText(stop.error ?? remove.error, t, "backtest");
  if (runs.length === 0) return <Text c="dimmed">{t("backtest.runs.empty")}</Text>;

  return (
    <Stack>
      {error && <Alert color="red">{error}</Alert>}
      <Table.ScrollContainer minWidth={860}>
        <Table striped highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>{t("backtest.runs.name")}</Table.Th>
              <Table.Th>{t("backtest.runs.period")}</Table.Th>
              <Table.Th>{t("backtest.runs.status")}</Table.Th>
              <Table.Th ta="right">{t("backtest.runs.result")}</Table.Th>
              <Table.Th>{t("backtest.runs.created")}</Table.Th>
              <Table.Th />
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {runs.map((run) => {
              const result = runReturn(run);
              const percent = run.progress_total > 0 ? Math.round((run.progress_done / run.progress_total) * 100) : 0;
              return (
                <Table.Tr key={run.id}>
                  <Table.Td>
                    <Anchor component="button" type="button" fw={600} onClick={() => onOpen(run.id)}>
                      {run.name}
                    </Anchor>
                    <Text size="xs" c="dimmed">
                      {run.strategies.join(", ")}
                      {Number(run.slippage_multiplier) !== 1 && ` · ${t("backtest.runs.slippage", { value: run.slippage_multiplier })}`}
                    </Text>
                  </Table.Td>
                  <Table.Td>
                    {formatDate(run.period_start, language)} - {formatDate(lastDay(run.period_end), language)}
                  </Table.Td>
                  <Table.Td>
                    <RunStatusBadge run={run} />
                    {run.status === "running" && (
                      <Stack gap={2} mt={4} maw={180}>
                        <Progress value={percent} size="sm" aria-label={t("backtest.runs.progress")} />
                        <Text size="xs" c="dimmed">
                          {percent}% · {run.progress_label ?? ""}
                        </Text>
                      </Stack>
                    )}
                    {run.error && run.status !== "running" && (
                      <Text size="xs" c={run.status === "failed" ? "red" : "dimmed"}>
                        {run.error}
                      </Text>
                    )}
                  </Table.Td>
                  <Table.Td ta="right" c={result === null ? undefined : result >= 0 ? "teal" : "red"}>
                    {formatPercent(result, language)}
                  </Table.Td>
                  <Table.Td>{formatDateTime(run.created_at, language)}</Table.Td>
                  <Table.Td>
                    <Group gap="xs" justify="flex-end" wrap="nowrap">
                      <Button size="xs" variant="default" onClick={() => onOpen(run.id)}>
                        {t("backtest.runs.open")}
                      </Button>
                      {isRunActive(run) ? (
                        <Button size="xs" variant="default" color="red" loading={stop.isPending} onClick={() => stop.mutate(run.id)}>
                          {t("backtest.runs.stop")}
                        </Button>
                      ) : (
                        <ConfirmButton
                          size="xs"
                          variant="subtle"
                          color="red"
                          label={t("backtest.runs.delete")}
                          title={t("backtest.runs.deleteTitle")}
                          message={t("backtest.runs.deleteMessage", { name: run.name })}
                          confirmLabel={t("backtest.runs.delete")}
                          onConfirm={() => remove.mutate(run.id)}
                        />
                      )}
                    </Group>
                  </Table.Td>
                </Table.Tr>
              );
            })}
          </Table.Tbody>
        </Table>
      </Table.ScrollContainer>
    </Stack>
  );
}
