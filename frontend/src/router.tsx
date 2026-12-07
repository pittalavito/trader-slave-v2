import type { QueryClient } from "@tanstack/react-query";
import { createRootRouteWithContext, createRoute, createRouter, Outlet, redirect } from "@tanstack/react-router";
import { meQuery } from "./auth/session";
import { parseBacktestSearch } from "./backtest/helpers/backtestSearch";
import { AppLayout } from "./layout/AppLayout";
import { parseMarketSearch } from "./market/helpers/marketSearch";
import { BacktestPage } from "./pages/BacktestPage";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { MarketDataPage } from "./pages/MarketDataPage";
import { SettingsPage } from "./pages/SettingsPage";
import { parseSettingsSearch } from "./settings/helpers/settingsSearch";

const rootRoute = createRootRouteWithContext<{ queryClient: QueryClient }>()({ component: Outlet });

const loginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: "/login",
  beforeLoad: async ({ context }) => {
    if (await context.queryClient.ensureQueryData(meQuery)) throw redirect({ to: "/" });
  },
  component: LoginPage,
});

/** Every page under this route needs a logged-in user; otherwise it goes to the login page. */
const protectedRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: "protected",
  beforeLoad: async ({ context }) => {
    if (!(await context.queryClient.ensureQueryData(meQuery))) throw redirect({ to: "/login" });
  },
  component: AppLayout,
});

const homeRoute = createRoute({ getParentRoute: () => protectedRoute, path: "/", component: HomePage });

/** Admin-only pages: other roles go back to the home. */
async function requireAdmin({ context }: { context: { queryClient: QueryClient } }) {
  const user = await context.queryClient.ensureQueryData(meQuery);
  if (user?.role !== "admin") throw redirect({ to: "/" });
}

/** Open tab, filters and chart position live in the address, so a view can be reopened or shared. */
const marketDataRoute = createRoute({
  getParentRoute: () => protectedRoute,
  path: "/market-data",
  beforeLoad: requireAdmin,
  validateSearch: parseMarketSearch,
  component: function MarketDataRoute() {
    return <MarketDataPage search={marketDataRoute.useSearch()} />;
  },
});

/** Report and chosen trade live in the address, so a report can be reopened or shared. */
const backtestRoute = createRoute({
  getParentRoute: () => protectedRoute,
  path: "/backtest",
  beforeLoad: requireAdmin,
  validateSearch: parseBacktestSearch,
  component: function BacktestRoute() {
    return <BacktestPage search={backtestRoute.useSearch()} />;
  },
});

/** Admin settings, one tab per topic: for now the cost profiles. */
const settingsRoute = createRoute({
  getParentRoute: () => protectedRoute,
  path: "/settings",
  beforeLoad: requireAdmin,
  validateSearch: parseSettingsSearch,
  component: function SettingsRoute() {
    return <SettingsPage search={settingsRoute.useSearch()} />;
  },
});

const routeTree = rootRoute.addChildren([
  loginRoute,
  protectedRoute.addChildren([homeRoute, marketDataRoute, backtestRoute, settingsRoute]),
]);

export function buildRouter(queryClient: QueryClient) {
  return createRouter({ routeTree, context: { queryClient } });
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof buildRouter>;
  }
}
