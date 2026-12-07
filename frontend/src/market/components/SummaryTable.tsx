import { Alert, Badge, Button, Table, Text, Title } from "@mantine/core";
import { Link, useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { formatDate, formatDateTime, formatNumber } from "../../shared/format";
import { useLockMarket, useUpdateMarket } from "../api/marketQueries";
import { anomaliesToReview, estimateMinutes, isActive, isQueueFull, monthsUntil, stageOf } from "../helpers/importFlow";
import type { ImportJobResponse, MarketSummaryResponse, Stage } from "../models/marketModels";

// The market name always opens its chart, in every stage: looking is not a step of the data path.

const LINK_STYLE = { color: "var(--mantine-color-anchor)", textDecoration: "none", fontWeight: 500 };

const STAGE_COLORS: Record<Stage, string> = { loading: "blue", toReview: "orange", checked: "teal", locked: "gray" };

/** Every stored market with where it is on the data path (load, check, lock, update) and its only next action. */
export function SummaryTable({ markets, jobs }: { markets: MarketSummaryResponse[]; jobs: ImportJobResponse[] }) {
  const { t, i18n } = useTranslation();
  const lock = useLockMarket();
  const update = useUpdateMarket();
  const error = errorText(lock.error ?? update.error, t, "market");
  return (
    <>
      <Title order={3}>{t("market.summary.title")}</Title>
      {error && <Alert color="red">{error}</Alert>}
      {markets.length === 0 ? (
        <Text c="dimmed">{t("market.summary.empty")}</Text>
      ) : (
        <Table.ScrollContainer minWidth={720}>
          <Table striped verticalSpacing="sm">
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("market.summary.market")}</Table.Th>
                <Table.Th>{t("market.summary.period")}</Table.Th>
                <Table.Th ta="right">{t("market.summary.candles")}</Table.Th>
                <Table.Th>{t("market.summary.stage")}</Table.Th>
                <Table.Th />
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {markets.map((market) => (
                <Table.Tr key={market.market_id}>
                  <Table.Td>
                    <Link
                      to="/market-data"
                      search={{ tab: "chart", market: market.market_id }}
                      title={t("market.summary.openChart")}
                      style={LINK_STYLE}
                    >
                      {market.symbol} {t(`market.types.${market.market_type}`)}
                    </Link>
                    <Text size="xs" c="dimmed">
                      {market.source}
                    </Text>
                  </Table.Td>
                  <Table.Td>
                    {market.first_time
                      ? `${formatDate(market.first_time, i18n.language)} → ${formatDateTime(market.last_time, i18n.language)}`
                      : "-"}
                  </Table.Td>
                  <Table.Td ta="right">{formatNumber(market.candles, i18n.language)}</Table.Td>
                  <StageCells market={market} jobs={jobs} onLock={lock.mutate} onUpdate={update.mutate} />
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}
    </>
  );
}

type StageProps = {
  market: MarketSummaryResponse;
  jobs: ImportJobResponse[];
  onLock: (id: number) => void;
  onUpdate: (id: number) => void;
};

function StageCells({ market, jobs, onLock, onUpdate }: StageProps) {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const stage = stageOf(market, jobs.filter(isActive));
  const name = `${market.symbol} ${t(`market.types.${market.market_type}`)}`;
  const label = {
    loading: t("market.stage.loading"),
    toReview: t("market.stage.toReview", { count: anomaliesToReview(market) }),
    checked: t("market.stage.checked"),
    locked: t("market.stage.locked", { date: formatDateTime(market.locked_until, i18n.language) }),
  }[stage];
  return (
    <>
      <Table.Td>
        <Badge color={STAGE_COLORS[stage]} variant="light">
          {label}
        </Badge>
      </Table.Td>
      <Table.Td ta="right">
        {stage === "toReview" && (
          <Button
            size="xs"
            variant="light"
            onClick={() => void navigate({ to: "/market-data", search: { tab: "chart", market: market.market_id } })}
          >
            {t("market.stage.review")}
          </Button>
        )}
        {stage === "checked" && (
          <ConfirmButton
            size="xs"
            label={t("market.stage.lock")}
            title={t("market.stage.lockTitle", { name })}
            message={t("market.stage.lockMessage", { date: formatDateTime(market.last_time, i18n.language) })}
            confirmLabel={t("market.stage.lock")}
            onConfirm={() => onLock(market.market_id)}
          />
        )}
        {stage === "locked" && (
          <UpdateButton
            name={name}
            since={market.locked_until ?? market.last_time}
            disabled={isQueueFull(jobs)}
            onConfirm={() => onUpdate(market.market_id)}
          />
        )}
      </Table.Td>
    </>
  );
}

type UpdateProps = { name: string; since: string | null; disabled: boolean; onConfirm: () => void };

function UpdateButton({ name, since, disabled, onConfirm }: UpdateProps) {
  const { t } = useTranslation();
  const months = since ? monthsUntil(since) : 1;
  return (
    <ConfirmButton
      size="xs"
      variant="light"
      disabled={disabled}
      label={t("market.stage.update")}
      title={t("market.stage.updateTitle", { name })}
      message={t("market.estimate", { marketMonths: months, minutes: estimateMinutes(months) })}
      confirmLabel={t("market.stage.update")}
      onConfirm={onConfirm}
    />
  );
}
