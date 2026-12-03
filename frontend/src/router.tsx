import type { QueryClient } from "@tanstack/react-query";
import { createRootRouteWithContext, createRoute, createRouter, Outlet, redirect } from "@tanstack/react-router";
import { meQuery } from "./auth/session";
import { TIMEFRAMES, type Timeframe } from "./market/chartQueries";
import { AppLayout } from "./pages/AppLayout";
import { HomePage } from "./pages/HomePage";
import { LoginPage } from "./pages/LoginPage";
import { type ChartSearch, MarketChartPage } from "./pages/MarketChartPage";
import { MarketDataPage } from "./pages/MarketDataPage";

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

const marketDataRoute = createRoute({
  getParentRoute: () => protectedRoute,
  path: "/market-data",
  beforeLoad: requireAdmin,
  component: MarketDataPage,
});

/** Market, timeframe, loaded point and selected anomaly live in the address, so a chart can be reopened or shared. */
const marketChartRoute = createRoute({
  getParentRoute: () => protectedRoute,
  path: "/market-data/chart",
  beforeLoad: requireAdmin,
  validateSearch: (search: Record<string, unknown>): ChartSearch => ({
    market: Number(search.market),
    timeframe: TIMEFRAMES.includes(search.timeframe as Timeframe) ? (search.timeframe as Timeframe) : undefined,
    at: typeof search.at === "string" ? search.at : undefined,
    anomaly: search.anomaly === undefined ? undefined : Number(search.anomaly),
  }),
  component: function MarketChartRoute() {
    return <MarketChartPage search={marketChartRoute.useSearch()} />;
  },
});

const routeTree = rootRoute.addChildren([loginRoute, protectedRoute.addChildren([homeRoute, marketDataRoute, marketChartRoute])]);

export function buildRouter(queryClient: QueryClient) {
  return createRouter({ routeTree, context: { queryClient } });
}

declare module "@tanstack/react-router" {
  interface Register {
    router: ReturnType<typeof buildRouter>;
  }
}
