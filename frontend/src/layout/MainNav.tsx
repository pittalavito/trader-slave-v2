import { NavLink, Stack, Text } from "@mantine/core";
import { Link, useRouterState } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import type { User } from "../auth/session";

type Role = User["role"];

type NavKey = "home" | "portfolios" | "strategies" | "backtest" | "marketData" | "engine" | "users" | "events" | "settings";

/** A menu entry: `to` is set once its page exists; until then it is shown greyed out as "coming soon". */
type NavItem = { key: NavKey; to?: "/" | "/market-data" | "/backtest" | "/settings"; roles: readonly Role[] };

const EVERYONE: readonly Role[] = ["admin", "user", "observer"];

const ADMIN: readonly Role[] = ["admin"];

// The final menu of the app, in its final order: pages not built yet stay visible so the frame does not change later.

const NAV_ITEMS: readonly NavItem[] = [
  { key: "home", to: "/", roles: EVERYONE },
  { key: "portfolios", roles: EVERYONE },
  { key: "strategies", roles: EVERYONE },
  { key: "backtest", to: "/backtest", roles: ADMIN }, // only the admin, for now
  { key: "marketData", to: "/market-data", roles: ADMIN },
  { key: "engine", roles: ADMIN },
  { key: "users", roles: ADMIN },
  { key: "events", roles: EVERYONE },
  { key: "settings", to: "/settings", roles: ADMIN },
];

function isActive(to: string, path: string): boolean {
  return to === "/" ? path === "/" : path === to || path.startsWith(`${to}/`);
}

/** Left menu of the protected pages, filtered by the role of the signed-in user. */
export function MainNav({ role, onNavigate }: { role: Role; onNavigate: () => void }) {
  const { t } = useTranslation();
  const path = useRouterState({ select: (state) => state.location.pathname });
  return (
    <Stack gap={2}>
      <Text size="xs" c="dimmed" px="sm" pb="xs">
        {t(`roles.${role}`)}
      </Text>
      {NAV_ITEMS.filter((item) => item.roles.includes(role)).map((item) =>
        item.to ? (
          <NavLink
            key={item.key}
            component={Link}
            to={item.to}
            label={t(`nav.${item.key}`)}
            active={isActive(item.to, path)}
            onClick={onNavigate}
          />
        ) : (
          <NavLink key={item.key} label={t(`nav.${item.key}`)} description={t("nav.soon")} disabled />
        ),
      )}
    </Stack>
  );
}
