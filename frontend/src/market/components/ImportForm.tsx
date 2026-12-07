import { Alert, Group, MultiSelect, Paper, Stack, TextInput, Title } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { useStartImport } from "../api/marketQueries";
import { estimateMinutes, isQueueFull, marketKey, monthsUntil, oneYearAgo, requestKeys } from "../helpers/importFlow";
import {
  COINS,
  type ImportCoinType,
  type ImportJobResponse,
  MARKET_TYPES,
  type MarketSummaryResponse,
  type MarketType,
} from "../models/marketModels";

/** First load of markets not locked yet: locked markets only get the Update button of their row. */
export function ImportForm({ markets, jobs }: { markets: MarketSummaryResponse[]; jobs: ImportJobResponse[] }) {
  const { t } = useTranslation();
  const start = useStartImport();
  // Nothing is chosen at the start: every import is a deliberate choice of coins and markets.
  const [coins, setCoins] = useState<string[]>([]);
  const [marketTypes, setMarketTypes] = useState<string[]>([]);
  const [since, setSince] = useState(oneYearAgo());

  const request = { coins: coins as ImportCoinType[], market_types: marketTypes as MarketType[], since };
  const lockedKeys = markets.filter((market) => market.locked_until).map((market) => marketKey(market.symbol, market.market_type));
  const locked = requestKeys(request).filter((key) => lockedKeys.includes(key));
  const isQueueBusy = isQueueFull(jobs);
  const marketMonths = coins.length * marketTypes.length * (since ? monthsUntil(since) : 0);
  const notice = isQueueBusy
    ? t("market.form.queueFull")
    : locked.length > 0
      ? t("market.form.locked", { markets: locked.join(", ") })
      : null;
  const error = errorText(start.error, t, "market");

  return (
    <Paper withBorder p="md" radius="md">
      <Stack>
        <Title order={3}>{t("market.form.title")}</Title>
        <MultiSelect
          label={t("market.form.coins")}
          placeholder={coins.length === 0 ? t("market.form.coinsPlaceholder") : undefined}
          data={COINS}
          value={coins}
          onChange={setCoins}
          searchable
          clearable
          maw={420}
        />
        <MultiSelect
          label={t("market.form.types")}
          placeholder={marketTypes.length === 0 ? t("market.form.typesPlaceholder") : undefined}
          data={MARKET_TYPES.map((type) => ({ value: type, label: t(`market.types.${type}`) }))}
          value={marketTypes}
          onChange={setMarketTypes}
          clearable
          maw={420}
        />
        <TextInput
          type="date"
          label={t("market.form.since")}
          description={t("market.form.sinceHint")}
          required
          maw={220}
          value={since}
          onChange={(e) => setSince(e.currentTarget.value)}
        />
        {notice && <Alert color="yellow">{notice}</Alert>}
        {error && <Alert color="red">{error}</Alert>}
        <Group>
          <ConfirmButton
            loading={start.isPending}
            disabled={coins.length === 0 || marketTypes.length === 0 || !since || notice !== null}
            label={t("market.form.submit")}
            title={t("market.form.confirmTitle")}
            message={t("market.estimate", { marketMonths, minutes: estimateMinutes(marketMonths) })}
            confirmLabel={t("market.form.submit")}
            onConfirm={() => start.mutate(request)}
          />
        </Group>
      </Stack>
    </Paper>
  );
}
