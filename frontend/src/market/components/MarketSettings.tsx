import { Accordion, Alert, Group, Stack, Text } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { formatDateTime } from "../../shared/format";
import { useUnlockMarket } from "../api/marketQueries";
import type { MarketSummaryResponse } from "../models/marketModels";

/** Exceptions kept away from the data path: for now only unlocking a locked history. */
export function MarketSettings({ markets }: { markets: MarketSummaryResponse[] }) {
  const { t, i18n } = useTranslation();
  const unlock = useUnlockMarket();
  const locked = markets.filter((market) => market.locked_until);
  const error = errorText(unlock.error, t, "market");
  return (
    <Accordion variant="contained">
      <Accordion.Item value="settings">
        <Accordion.Control>{t("market.settings.lockedTitle")}</Accordion.Control>
        <Accordion.Panel>
          <Stack gap="sm">
            <Text size="sm" c="dimmed">
              {t("market.settings.intro")}
            </Text>
            {error && <Alert color="red">{error}</Alert>}
            {locked.length === 0 && <Text size="sm">{t("market.settings.noneLocked")}</Text>}
            {locked.map((market) => {
              const name = `${market.symbol} ${t(`market.types.${market.market_type}`)}`;
              return (
                <Group key={market.market_id} justify="space-between">
                  <Text size="sm">
                    {t("market.settings.lockedRow", { name, date: formatDateTime(market.locked_until, i18n.language) })}
                  </Text>
                  <ConfirmButton
                    size="xs"
                    variant="default"
                    color="red"
                    label={t("market.settings.unlock")}
                    title={t("market.settings.unlockTitle", { name })}
                    message={t("market.settings.unlockMessage")}
                    confirmLabel={t("market.settings.unlock")}
                    onConfirm={() => unlock.mutate(market.market_id)}
                  />
                </Group>
              );
            })}
          </Stack>
        </Accordion.Panel>
      </Accordion.Item>
    </Accordion>
  );
}
