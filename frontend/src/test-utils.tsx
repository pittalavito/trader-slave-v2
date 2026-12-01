import { MantineProvider } from "@mantine/core";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { render } from "@testing-library/react";
import { vi } from "vitest";
import { buildRouter } from "./router";

export type Route = { status: number; body?: unknown };

/** Fake backend: answers each "METHOD /path" with the given status and body. */
export function fakeApi(routes: Record<string, Route | (() => Route)>) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: Request) => {
      const key = `${input.method} ${new URL(input.url).pathname}`;
      const found = routes[key];
      const route = typeof found === "function" ? found() : (found ?? { status: 404 });
      return new Response(route.body === undefined ? null : JSON.stringify(route.body), {
        status: route.status,
        headers: { "Content-Type": "application/json" },
      });
    }),
  );
}

export function renderApp() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <MantineProvider>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={buildRouter(queryClient)} />
      </QueryClientProvider>
    </MantineProvider>,
  );
}
