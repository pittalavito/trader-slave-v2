import { Button, Group, Stack, Table, Text } from "@mantine/core";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { formatPercent } from "../../shared/format";
import { profilesQuery } from "../api/costProfileQueries";
import type { CostProfileResponse } from "../models/costProfileModels";
import { ProfileModal } from "./ProfileModal";

/** Which profile the window shows: an existing one, a new one, or none (window closed). */
type Editing = { profile: CostProfileResponse | undefined } | null;

/** The cost profiles as a table; a row opens its form in a window, the button opens an empty one. */
export function CostProfilesTab() {
  const { t, i18n } = useTranslation();
  const { data: profiles } = useSuspenseQuery(profilesQuery);
  const [editing, setEditing] = useState<Editing>(null);
  const percent = (value: string) => formatPercent(value, i18n.language, false, 3);

  return (
    <Stack>
      <Group justify="space-between">
        <Text c="dimmed" maw={800}>
          {t("costProfiles.intro")}
        </Text>
        <Button onClick={() => setEditing({ profile: undefined })}>{t("costProfiles.new")}</Button>
      </Group>
      {profiles.length === 0 ? (
        <Text>{t("costProfiles.empty")}</Text>
      ) : (
        <Table.ScrollContainer minWidth={700}>
          <Table highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t("costProfiles.name")}</Table.Th>
                <Table.Th>{t("costProfiles.marketType")}</Table.Th>
                <Table.Th>{t("costProfiles.makerFee")}</Table.Th>
                <Table.Th>{t("costProfiles.takerFee")}</Table.Th>
                <Table.Th>{t("costProfiles.defaultSlippage")}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {profiles.map((profile) => (
                <Table.Tr key={profile.id} onClick={() => setEditing({ profile })} style={{ cursor: "pointer" }}>
                  <Table.Td>{profile.name}</Table.Td>
                  <Table.Td>{t(`market.types.${profile.market_type}`)}</Table.Td>
                  <Table.Td>{percent(profile.maker_fee)}</Table.Td>
                  <Table.Td>{percent(profile.taker_fee)}</Table.Td>
                  <Table.Td>{percent(profile.default_slippage)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </Table.ScrollContainer>
      )}
      {editing && <ProfileModal profile={editing.profile} onClose={() => setEditing(null)} />}
    </Stack>
  );
}
