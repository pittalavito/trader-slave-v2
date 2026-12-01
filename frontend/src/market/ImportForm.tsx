import { Alert, Button, Checkbox, Group, Paper, Stack, TextInput, Title } from "@mantine/core";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { ApiError } from "../api/client";
import { COINS, type Coin, MARKET_TYPES, type MarketType, useStartImport } from "./queries";

/** Start date proposed by the form: one year ago, as YYYY-MM-DD. */
export function oneYearAgo(today: Date = new Date()): string {
  const date = new Date(Date.UTC(today.getUTCFullYear() - 1, today.getUTCMonth(), today.getUTCDate()));
  return date.toISOString().slice(0, 10);
}

export function ImportForm() {
  const { t } = useTranslation();
  const start = useStartImport();
  const [coins, setCoins] = useState<string[]>([...COINS]);
  const [marketTypes, setMarketTypes] = useState<string[]>([...MARKET_TYPES]);
  const [since, setSince] = useState(oneYearAgo());

  function submit(event: FormEvent) {
    event.preventDefault();
    start.mutate({ coins: coins as Coin[], market_types: marketTypes as MarketType[], since });
  }

  const error =
    start.error instanceof ApiError && start.error.code === "since_in_future"
      ? t("market.form.future")
      : start.error && t("market.form.error");

  return (
    <Paper withBorder p="md" radius="md">
      <form onSubmit={submit}>
        <Stack>
          <Title order={3}>{t("market.form.title")}</Title>
          <Checkbox.Group label={t("market.form.coins")} value={coins} onChange={setCoins}>
            <Group mt="xs">
              {COINS.map((coin) => (
                <Checkbox key={coin} value={coin} label={coin} />
              ))}
            </Group>
          </Checkbox.Group>
          <Checkbox.Group label={t("market.form.types")} value={marketTypes} onChange={setMarketTypes}>
            <Group mt="xs">
              {MARKET_TYPES.map((type) => (
                <Checkbox key={type} value={type} label={t(`market.types.${type}`)} />
              ))}
            </Group>
          </Checkbox.Group>
          <TextInput
            type="date"
            label={t("market.form.since")}
            description={t("market.form.sinceHint")}
            required
            maw={220}
            value={since}
            onChange={(e) => setSince(e.currentTarget.value)}
          />
          {error && <Alert color="red">{error}</Alert>}
          <Group>
            <Button type="submit" loading={start.isPending} disabled={coins.length === 0 || marketTypes.length === 0 || !since}>
              {t("market.form.submit")}
            </Button>
          </Group>
        </Stack>
      </form>
    </Paper>
  );
}
