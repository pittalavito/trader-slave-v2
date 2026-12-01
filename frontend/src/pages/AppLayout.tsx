import { AppShell, Button, Group, Text } from "@mantine/core";
import { useSuspenseQuery } from "@tanstack/react-query";
import { Link, Outlet, useNavigate } from "@tanstack/react-router";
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
    <AppShell header={{ height: { base: 96, sm: 56 } }} padding="md">
      <AppShell.Header px="md">
        <Group h="100%" justify="space-between" gap={0} py={{ base: 6, sm: 0 }}>
          <Group gap="xs">
            <Text fw={700} mr="sm">
              {t("appName")}
            </Text>
            <Button
              component={Link}
              to="/"
              variant="subtle"
              size="xs"
              activeOptions={{ exact: true }}
              activeProps={{ "data-active": true }}
            >
              {t("nav.home")}
            </Button>
            {user?.role === "admin" && (
              <Button component={Link} to="/market-data" variant="subtle" size="xs">
                {t("nav.marketData")}
              </Button>
            )}
          </Group>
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
