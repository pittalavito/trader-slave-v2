import { Alert, Button, Group, Modal, SegmentedControl, SimpleGrid, Stack, Table, Text, Textarea, TextInput } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { COINS, type ImportCoinType, MARKET_TYPES, type MarketType } from "../../market/models/marketModels";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { useDeleteProfile, useSaveProfile } from "../api/costProfileQueries";
import { type CoinDraft, emptyDraft, isDraftValid, type ProfileDraft, toDraft, toRequest } from "../helpers/profileDraft";
import type { CostProfileResponse } from "../models/costProfileModels";

type Props = { profile: CostProfileResponse | undefined; onClose: () => void };

/** The form of one profile in a window: all its values, with save and, for an existing profile, delete. */
export function ProfileModal({ profile, onClose }: Props) {
  const { t } = useTranslation();
  const save = useSaveProfile();
  const remove = useDeleteProfile();
  const [draft, setDraft] = useState<ProfileDraft>(profile ? toDraft(profile) : emptyDraft());
  const update = (change: Partial<ProfileDraft>) => setDraft((previous) => ({ ...previous, ...change }));
  const updateCoin = (coin: ImportCoinType, change: Partial<CoinDraft>) =>
    setDraft((previous) => ({ ...previous, coins: { ...previous.coins, [coin]: { ...previous.coins[coin], ...change } } }));
  const isValid = isDraftValid(draft);
  const error = errorText(save.error ?? remove.error, t, "costProfiles");
  const percent = (label: string, value: string, onChange: (value: string) => void) => (
    <TextInput label={label} value={value} onChange={(event) => onChange(event.currentTarget.value)} rightSection="%" inputMode="decimal" />
  );

  return (
    <Modal opened onClose={onClose} size="lg" title={profile ? t("costProfiles.editTitle", { name: profile.name }) : t("costProfiles.new")}>
      <Stack>
        <TextInput label={t("costProfiles.name")} value={draft.name} onChange={(event) => update({ name: event.currentTarget.value })} />
        <SegmentedControl
          value={draft.marketType}
          onChange={(value) => update({ marketType: value as MarketType })}
          data={MARKET_TYPES.map((type) => ({ value: type, label: t(`market.types.${type}`) }))}
        />
        <SimpleGrid cols={{ base: 1, sm: 3 }}>
          {percent(t("costProfiles.makerFee"), draft.makerFee, (makerFee) => update({ makerFee }))}
          {percent(t("costProfiles.takerFee"), draft.takerFee, (takerFee) => update({ takerFee }))}
          {percent(t("costProfiles.defaultSlippage"), draft.defaultSlippage, (defaultSlippage) => update({ defaultSlippage }))}
        </SimpleGrid>
        <Text fw={500}>{t("costProfiles.coins")}</Text>
        <Table>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>{t("costProfiles.coin")}</Table.Th>
              <Table.Th>{t("costProfiles.slippage")}</Table.Th>
              <Table.Th>{t("costProfiles.step")}</Table.Th>
              <Table.Th>{t("costProfiles.minimum")}</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {COINS.map((coin) => (
              <Table.Tr key={coin}>
                <Table.Td>{coin}</Table.Td>
                <Table.Td>
                  <TextInput
                    aria-label={`${t("costProfiles.slippage")} ${coin}`}
                    placeholder={t("costProfiles.slippageHint")}
                    value={draft.coins[coin].slippage}
                    onChange={(event) => updateCoin(coin, { slippage: event.currentTarget.value })}
                    rightSection="%"
                    inputMode="decimal"
                  />
                </Table.Td>
                <Table.Td>
                  <TextInput
                    aria-label={`${t("costProfiles.step")} ${coin}`}
                    value={draft.coins[coin].step}
                    onChange={(event) => updateCoin(coin, { step: event.currentTarget.value })}
                    inputMode="decimal"
                  />
                </Table.Td>
                <Table.Td>
                  <TextInput
                    aria-label={`${t("costProfiles.minimum")} ${coin}`}
                    value={draft.coins[coin].minimum}
                    onChange={(event) => updateCoin(coin, { minimum: event.currentTarget.value })}
                    inputMode="decimal"
                  />
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
        <Text size="sm" c="dimmed">
          {t("costProfiles.coinsHint")}
        </Text>
        <Textarea
          label={t("costProfiles.note")}
          value={draft.note}
          onChange={(event) => update({ note: event.currentTarget.value })}
          autosize
        />
        {!isValid && draft.name.trim() !== "" && (
          <Text size="sm" c="orange">
            {t("costProfiles.invalid")}
          </Text>
        )}
        {error && <Alert color="red">{error}</Alert>}
        <Group justify="space-between">
          {profile ? (
            <ConfirmButton
              color="red"
              variant="light"
              label={t("costProfiles.delete")}
              title={t("costProfiles.deleteTitle")}
              message={t("costProfiles.deleteMessage", { name: profile.name })}
              confirmLabel={t("costProfiles.delete")}
              onConfirm={() => remove.mutate(profile.id, { onSuccess: onClose })}
            />
          ) : (
            <span />
          )}
          <Group>
            <Button variant="default" onClick={onClose}>
              {t("confirm.cancel")}
            </Button>
            <Button
              disabled={!isValid}
              loading={save.isPending}
              onClick={() => save.mutate({ id: profile?.id, body: toRequest(draft) }, { onSuccess: onClose })}
            >
              {t("costProfiles.save")}
            </Button>
          </Group>
        </Group>
      </Stack>
    </Modal>
  );
}
