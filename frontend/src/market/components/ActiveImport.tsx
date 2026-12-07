import { Badge, Button, Group, Paper, Progress, Stack, Text } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { formatDateTime, formatNumber } from "../../shared/format";
import { useStopImport } from "../api/marketQueries";
import { describeRequest } from "../helpers/importFlow";
import type { ImportJobResponse } from "../models/marketModels";

/** An import waiting or running: progress month by month and the Stop button. */
export function ActiveImport({ job }: { job: ImportJobResponse }) {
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
              <Text size="sm">{positionText(job, t)}</Text>
              <Text size="sm" c="dimmed">
                {percent}% ·{" "}
                {t("market.active.candles", { count: job.candles_written, value: formatNumber(job.candles_written, i18n.language) })}
              </Text>
            </Group>
          </>
        )}
      </Stack>
    </Paper>
  );
}

/** "Mercato 1 di 2 (BTC/USDT spot) · mese 3 di 7 (2026-03)": markets follow the request order, coins first. */
function positionText(job: ImportJobResponse, t: ReturnType<typeof useTranslation>["t"]): string {
  const { market_number: market, month_number: month, months_per_market: months } = job;
  if (market === null || month === null || months === null) return t("market.active.preparing");
  const types = job.request.market_types;
  const coin = job.request.coins[Math.floor((market - 1) / types.length)];
  const type = types[(market - 1) % types.length];
  const name = `${coin}/USDT ${t(`market.types.${type}`)}`;
  const monthLabel = job.progress_label?.split(" ").at(-1) ?? "";
  const markets = job.request.coins.length * types.length;
  return t("market.active.position", { market, markets, name, month, months, monthLabel });
}

function waitingText(job: ImportJobResponse, t: ReturnType<typeof useTranslation>["t"], language: string): string {
  if (job.retry_at)
    return t("market.active.retry", { attempt: job.attempts + 1, time: formatDateTime(job.retry_at, language), error: job.error ?? "" });
  if (job.status === "pending") return t("market.active.queued");
  return t("market.active.started", { time: formatDateTime(job.started_at, language) });
}

export function StatusBadge({ job }: { job: ImportJobResponse }) {
  const { t } = useTranslation();
  const colors = { pending: "gray", running: "blue", done: "green", failed: "red", stopped: "yellow" } as const;
  return (
    <Badge color={colors[job.status]} variant="light">
      {t(`market.status.${job.status}`)}
    </Badge>
  );
}
