import { Badge, Button, Group, Paper, Progress, Stack, Text } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { describeRequest, formatDateTime, formatNumber } from "./format";
import { type ImportJob, useStopImport } from "./queries";

/** An import waiting or running: progress month by month and the Stop button. */
export function ActiveImport({ job }: { job: ImportJob }) {
  const { t, i18n } = useTranslation();
  const stop = useStopImport();
  const percent = job.progress_total > 0 ? Math.round((job.progress_done / job.progress_total) * 100) : 0;

  return (
    <Paper withBorder p="md" radius="md">
      <Stack gap="xs">
        <Group justify="space-between" wrap="nowrap" align="flex-start">
          <Stack gap={2}>
            <Group gap="xs">
              <StatusBadge job={job} />
              <Text fw={600}>{describeRequest(job, t, i18n.language)}</Text>
            </Group>
            <Text size="sm" c="dimmed">
              {waitingText(job, t, i18n.language)}
            </Text>
          </Stack>
          <Button
            variant="default"
            color="red"
            size="xs"
            style={{ flexShrink: 0 }}
            loading={stop.isPending}
            disabled={job.is_stop_requested}
            onClick={() => stop.mutate(job.id)}
          >
            {job.is_stop_requested ? t("market.active.stopping") : t("market.active.stop")}
          </Button>
        </Group>
        {job.status === "running" && (
          <>
            <Progress value={percent} aria-label={t("market.active.progress")} />
            <Group justify="space-between">
              <Text size="sm">{t("market.active.months", { done: job.progress_done, total: job.progress_total, percent })}</Text>
              <Text size="sm" c="dimmed">
                {job.progress_label} ·{" "}
                {t("market.active.candles", { count: job.candles_written, value: formatNumber(job.candles_written, i18n.language) })}
              </Text>
            </Group>
          </>
        )}
      </Stack>
    </Paper>
  );
}

function waitingText(job: ImportJob, t: ReturnType<typeof useTranslation>["t"], language: string): string {
  if (job.retry_at)
    return t("market.active.retry", { attempt: job.attempts + 1, time: formatDateTime(job.retry_at, language), error: job.error ?? "" });
  if (job.status === "pending") return t("market.active.queued");
  return t("market.active.started", { time: formatDateTime(job.started_at, language) });
}

export function StatusBadge({ job }: { job: ImportJob }) {
  const { t } = useTranslation();
  const colors = { pending: "gray", running: "blue", done: "green", failed: "red", stopped: "yellow" } as const;
  return (
    <Badge color={colors[job.status]} variant="light">
      {t(`market.status.${job.status}`)}
    </Badge>
  );
}
