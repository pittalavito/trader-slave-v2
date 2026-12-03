import { Alert, Group, MultiSelect, Paper, Stack, TextInput, Title } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { ConfirmButton } from "../shared/ConfirmButton";
import { estimateMinutes, isQueueFull, marketKey, monthsUntil, requestKeys } from "./flow";
import { errorText } from "./labels";
import { COINS, type Coin, type ImportJob, MARKET_TYPES, type MarketSummary, type MarketType, useStartImport } from "./queries";

/** Start date proposed by the form: one year ago, as YYYY-MM-DD. */
export function oneYearAgo(today: Date = new Date()): string {
  const date = new Date(Date.UTC(today.getUTCFullYear() - 1, today.getUTCMonth(), today.getUTCDate()));
  return date.toISOString().slice(0, 10);
}

/** First load of markets not locked yet: locked markets only get the Update button of their row. */
export function ImportForm({ markets, jobs }: { markets: MarketSummary[]; jobs: ImportJob[] }) {
  const { t } = useTranslation();
  const start = useStartImport();
  // Nothing is chosen at the start: every import is a deliberate choice of coins and markets.
  const [coins, setCoins] = useState<string[]>([]);
  const [marketTypes, setMarketTypes] = useState<string[]>([]);
  const [since, setSince] = useState(oneYearAgo());

  const request = { coins: coins as Coin[], market_types: marketTypes as MarketType[], since };
  const lockedKeys = markets.filter((market) => market.locked_until).map((market) => marketKey(market.symbol, market.market_type));
  const locked = requestKeys(request).filter((key) => lockedKeys.includes(key));
  const isQueueBusy = isQueueFull(jobs);
  const marketMonths = coins.length * marketTypes.length * (since ? monthsUntil(since) : 0);
  const notice = isQueueBusy
    ? t("market.form.queueFull")
    : locked.length > 0
      ? t("market.form.locked", { markets: locked.join(", ") })
      : null;
  const error = errorText(start.error, t);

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
