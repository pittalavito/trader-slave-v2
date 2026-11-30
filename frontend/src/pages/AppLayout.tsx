import { AppShell, Button, Group, Text } from "@mantine/core";
import { useSuspenseQuery } from "@tanstack/react-query";
import { Outlet, useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { meQuery, useLogout } from "../auth/session";
import { setLanguage } from "../i18n";

/** Frame of the protected pages: header with the app name, language switch and sign-out. */
export function AppLayout() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const logout = useLogout();
  const { data: user } = useSuspenseQuery(meQuery);

  return (
    <AppShell header={{ height: 56 }} padding="md">
      <AppShell.Header px="md">
        <Group h="100%" justify="space-between">
          <Text fw={700}>{t("appName")}</Text>
          <Group gap="xs">
            <Text size="sm" c="dimmed" visibleFrom="sm">
              {user?.email}
            </Text>
            <Button variant="subtle" size="xs" onClick={() => setLanguage(i18n.language === "it" ? "en" : "it")}>
              {t("language")}
            </Button>
            <Button
              variant="default"
              size="xs"
              loading={logout.isPending}
              onClick={() => logout.mutate(undefined, { onSuccess: () => void navigate({ to: "/login" }) })}
            >
              {t("logout")}
            </Button>
          </Group>
        </Group>
      </AppShell.Header>
      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
