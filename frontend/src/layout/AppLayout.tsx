import { AppShell, Burger, Button, Group, Text } from "@mantine/core";
import { useDisclosure } from "@mantine/hooks";
import { useSuspenseQuery } from "@tanstack/react-query";
import { Outlet, useNavigate } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { meQuery, useLogout } from "../auth/session";
import { setLanguage } from "../i18n";
import { MainNav } from "./MainNav";

/** Frame of the protected pages: header with the app name, language switch and sign-out, menu on the left. */
export function AppLayout() {
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const logout = useLogout();
  const { data: user } = useSuspenseQuery(meQuery);
  const [isMenuOpen, menu] = useDisclosure(false);

  return (
    <AppShell header={{ height: 56 }} navbar={{ width: 220, breakpoint: "sm", collapsed: { mobile: !isMenuOpen } }} padding="md">
      <AppShell.Header px="md">
        <Group h="100%" justify="space-between" wrap="nowrap">
          <Group gap="sm" wrap="nowrap">
            <Burger opened={isMenuOpen} onClick={menu.toggle} hiddenFrom="sm" size="sm" aria-label={t("nav.menu")} />
            <Text fw={700}>{t("appName")}</Text>
          </Group>
          <Group gap="xs" wrap="nowrap">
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
      <AppShell.Navbar p="xs">{user && <MainNav role={user.role} onNavigate={menu.close} />}</AppShell.Navbar>
      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
