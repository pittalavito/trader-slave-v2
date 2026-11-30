import "./i18n";
import { MantineProvider } from "@mantine/core";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "@tanstack/react-router";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, test, vi } from "vitest";
import { buildRouter } from "./router";

type Route = { status: number; body?: unknown };

/** Fake backend: answers each "METHOD /path" with the given status and body. */
function fakeApi(routes: Record<string, Route | (() => Route)>) {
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

function renderApp() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <MantineProvider>
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={buildRouter(queryClient)} />
      </QueryClientProvider>
    </MantineProvider>,
  );
}

const notLoggedIn = { status: 401, body: { error: { code: "not_authenticated", message: "", details: {} } } };
const admin = { id: 1, email: "admin@example.com", role: "admin" };

afterEach(() => vi.unstubAllGlobals());

test("without a session the app shows the login page, and a right password opens the home", async () => {
  let loggedIn = false;
  fakeApi({
    "GET /api/auth/me": () => (loggedIn ? { status: 200, body: admin } : notLoggedIn),
    "POST /api/auth/login": () => {
      loggedIn = true;
      return { status: 200, body: admin };
    },
  });
  renderApp();

  await userEvent.type(await screen.findByLabelText(/Email/), "admin@example.com");
  await userEvent.type(screen.getByLabelText(/Password/), "password-lunga-di-prova");
  await userEvent.click(screen.getByRole("button", { name: "Entra" }));

  expect(await screen.findByText("Ciao admin@example.com")).toBeInTheDocument();
  expect(screen.getByText("Ruolo: amministratore")).toBeInTheDocument();
});

test("a wrong password shows an error and stays on the login page", async () => {
  fakeApi({
    "GET /api/auth/me": notLoggedIn,
    "POST /api/auth/login": { status: 401, body: { error: { code: "wrong_credentials", message: "", details: {} } } },
  });
  renderApp();

  await userEvent.type(await screen.findByLabelText(/Email/), "admin@example.com");
  await userEvent.type(screen.getByLabelText(/Password/), "sbagliata");
  await userEvent.click(screen.getByRole("button", { name: "Entra" }));

  expect(await screen.findByText("Email o password sbagliate")).toBeInTheDocument();
});

test("sign out goes back to the login page", async () => {
  let loggedIn = true;
  fakeApi({
    "GET /api/auth/me": () => (loggedIn ? { status: 200, body: admin } : notLoggedIn),
    "POST /api/auth/logout": () => {
      loggedIn = false;
      return { status: 204 };
    },
  });
  renderApp();

  await userEvent.click(await screen.findByRole("button", { name: "Esci" }));
  expect(await screen.findByRole("button", { name: "Entra" })).toBeInTheDocument();
});
