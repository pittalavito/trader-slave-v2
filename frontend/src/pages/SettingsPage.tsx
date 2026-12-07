import { Stack, Tabs, Text, Title } from "@mantine/core";
import { useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { CostProfilesTab } from "../costProfiles/components/CostProfilesTab";
import { SETTINGS_TABS, type SettingsSearch, type SettingsTab } from "../settings/helpers/settingsSearch";

/** Admin settings of the app, one tab per topic; the open tab is kept in the address. */
export function SettingsPage({ search }: { search: SettingsSearch }) {
  const { t } = useTranslation();
  const navigate = useNavigate({ from: "/settings" });
  const tab = search.tab ?? "costProfiles";
  return (
    <Stack maw={1200}>
      <Title order={2}>{t("settings.title")}</Title>
      <Text c="dimmed">{t("settings.intro")}</Text>
      <Tabs value={tab} onChange={(value) => void navigate({ search: { tab: value as SettingsTab } })} keepMounted={false}>
        <Tabs.List mb="md">
          {SETTINGS_TABS.map((key) => (
            <Tabs.Tab key={key} value={key}>
              {t(`settings.tabs.${key}`)}
            </Tabs.Tab>
          ))}
        </Tabs.List>
        <Tabs.Panel value="costProfiles">
          <CostProfilesTab />
        </Tabs.Panel>
      </Tabs>
    </Stack>
  );
}
