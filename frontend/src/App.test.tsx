import { screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import "./i18n";
import userEvent from "@testing-library/user-event";
import { fakeApi, renderApp } from "./test-utils";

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

test("the left menu shows the pages of the role: built ones as links, the others as coming soon", async () => {
  fakeApi({ "GET /api/auth/me": { status: 200, body: { ...admin, role: "user" } } });
  renderApp();

  expect(await screen.findByRole("link", { name: "Panoramica" })).toHaveAttribute("href", "/");
  expect(screen.queryByText("Dati di mercato")).not.toBeInTheDocument();
  expect(screen.getByText("Portafogli").closest("a")).toHaveAttribute("data-disabled", "true");
});
