import { Alert, Badge, Button, Group, Stack, Text, TextInput, UnstyledButton } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { errorText } from "../../shared/errors";
import { formatDateTime } from "../../shared/format";
import { useDecideAnomaly } from "../api/chartQueries";
import { anomalyLabels } from "../helpers/chartOverlays";
import type { AnomalyResponse } from "../models/chartModels";

type Props = {
  anomalies: AnomalyResponse[];
  total: number;
  isLocked: boolean;
  selectedId?: number;
  onSelect: (anomaly: AnomalyResponse) => void;
};

/** The anomalies still to review, oldest first: a click shows one on the chart, then fill (gaps only) or keep. */
export function AnomalyList({ anomalies, total, isLocked, selectedId, onSelect }: Props) {
  const { t, i18n } = useTranslation();
  const labels = anomalyLabels(anomalies);
  if (anomalies.length === 0) return <Text c="dimmed">{t(isLocked ? "chart.noAnomaliesLocked" : "chart.noAnomalies")}</Text>;
  return (
    <Stack gap={4}>
      {anomalies.map((anomaly) => (
        <UnstyledButton
          key={anomaly.id}
          onClick={() => onSelect(anomaly)}
          p="xs"
          style={{ borderRadius: 8, background: anomaly.id === selectedId ? "var(--mantine-color-blue-light)" : undefined }}
        >
          <Group justify="space-between" wrap="nowrap" gap="xs">
            <Badge color={anomaly.anomaly_type === "gap" ? "red" : "orange"} variant="light" style={{ flexShrink: 0 }}>
              {labels.get(anomaly.id)} · {t(`chart.anomalyType.${anomaly.anomaly_type}`)}
            </Badge>
            <Text size="sm">{periodText(anomaly, i18n.language)}</Text>
          </Group>
          <Text size="xs" c="dimmed" mt={2}>
            {detailText(anomaly, t)}
          </Text>
        </UnstyledButton>
      ))}
      {selectedId !== undefined && <Decision anomaly={anomalies.find((a) => a.id === selectedId)} />}
      {total > anomalies.length && (
        <Text size="xs" c="dimmed" ta="center">
          {t("chart.more", { count: total - anomalies.length })}
        </Text>
      )}
    </Stack>
  );
}

function Decision({ anomaly }: { anomaly?: AnomalyResponse }) {
  const { t } = useTranslation();
  const decide = useDecideAnomaly();
  const [note, setNote] = useState("");
  if (!anomaly) return null;
  const error = errorText(decide.error, t, "market");
  const send = (decision: "fill" | "keep") => decide.mutate({ id: anomaly.id, decision, note }, { onSuccess: () => setNote("") });
  return (
    <Stack gap="xs" mt="xs">
      <TextInput
        size="xs"
        placeholder={t("chart.note")}
        aria-label={t("chart.note")}
        value={note}
        onChange={(e) => setNote(e.currentTarget.value)}
      />
      <Group gap="xs">
        {anomaly.anomaly_type === "gap" && (
          <Button size="xs" loading={decide.isPending} onClick={() => send("fill")}>
            {t("chart.fill")}
          </Button>
        )}
        <Button size="xs" variant="default" loading={decide.isPending} onClick={() => send("keep")}>
          {t("chart.keep")}
        </Button>
      </Group>
      {error && <Alert color="red">{error}</Alert>}
    </Stack>
  );
}

function periodText(anomaly: AnomalyResponse, language: string): string {
  const start = formatDateTime(anomaly.start_time, language);
  return anomaly.start_time === anomaly.end_time ? start : `${start} → ${formatDateTime(anomaly.end_time, language)}`;
}

function detailText(anomaly: AnomalyResponse, t: ReturnType<typeof useTranslation>["t"]): string {
  const details = anomaly.details;
  if ("missing_minutes" in details) return t("chart.missing", { count: details.missing_minutes });
  if ("old" in details) return t("chart.corrected", { old: details.old.close, new: details.new.close });
  const move = details.previous_close ? ((Number(details.close) / Number(details.previous_close) - 1) * 100).toFixed(1) : null;
  return move === null ? t("chart.suspiciousFirst") : t("chart.suspicious", { move, low: details.low, high: details.high });
}
