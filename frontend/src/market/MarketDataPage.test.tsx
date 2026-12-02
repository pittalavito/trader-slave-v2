import "../i18n";
import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { fakeApi, renderApp } from "../test-utils";
import type { ImportJob, ImportRequest } from "./queries";

const admin = { id: 1, email: "admin@example.com", role: "admin" };
const request: ImportRequest = { coins: ["SOL", "BTC", "ETH"], market_types: ["spot", "perpetual"], since: "2025-12-01" };

function job(overrides: Partial<ImportJob>): ImportJob {
  return {
    id: 1,
    status: "running",
    request,
    attempts: 1,
    is_stop_requested: false,
    progress_done: 7,
    progress_total: 78,
    progress_label: "SOL/USDT spot 2026-06",
    market_number: 1,
    month_number: 7,
    months_per_market: 13,
    candles_written: 302400,
    anomalies_found: null,
    error: null,
    created_at: "2026-12-01T20:00:00Z",
    started_at: "2026-12-01T20:00:01Z",
    finished_at: null,
    retry_at: null,
    ...overrides,
  };
}

beforeEach(() => window.history.pushState({}, "", "/market-data"));
afterEach(() => vi.unstubAllGlobals());

test("the page shows the running import with its progress, the stored data and the history", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/imports": {
      status: 200,
      body: [job({}), job({ id: 0, status: "done", progress_done: 3, finished_at: "2026-11-30T10:00:00Z" })],
    },
    "GET /api/market/summary": {
      status: 200,
      body: [
        {
          market_id: 1,
          source: "binance",
          market_type: "spot",
          symbol: "SOL/USDT",
          first_time: "2025-12-01T00:00:00Z",
          last_time: "2026-06-30T23:59:00Z",
          candles: 302400,
          gaps_to_review: 2,
          suspicious_to_review: 0,
        },
      ],
    },
  });
  renderApp();

  expect(await screen.findByRole("heading", { name: "Dati di mercato" })).toBeInTheDocument();
  expect(screen.getByText("Mercato 1 di 6 (SOL/USDT spot) · mese 7 di 13 (2026-06)")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Ferma" })).toBeInTheDocument();
  expect(screen.getByText("Dati salvati")).toBeInTheDocument();
  expect(screen.getAllByText("SOL/USDT spot").length).toBeGreaterThan(0);
  expect(screen.getAllByText("finito").length).toBe(1);
});

test("the form sends coins, markets and start date", async () => {
  const sent: unknown[] = [];
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/summary": { status: 200, body: [] },
  });
  const fakeFetch = vi.mocked(globalThis.fetch);
  const answer = fakeFetch.getMockImplementation();
  fakeFetch.mockImplementation(async (input) => {
    const req = input as Request;
    if (req.method === "POST") {
      sent.push(await req.clone().json());
      return new Response(JSON.stringify(job({ status: "pending" })), { status: 201, headers: { "Content-Type": "application/json" } });
    }
    return answer ? answer(input) : new Response(null, { status: 404 });
  });
  renderApp();

  const form = (await screen.findByRole("heading", { name: "Nuovo caricamento" })).closest("form") as HTMLFormElement;
  await userEvent.click(within(form).getByLabelText("ETH"));
  await userEvent.click(within(form).getByLabelText("perpetui"));
  const since = within(form).getByLabelText(/Data di inizio/);
  await userEvent.clear(since);
  await userEvent.type(since, "2024-01-01");
  await userEvent.click(within(form).getByRole("button", { name: "Avvia caricamento" }));

  await vi.waitFor(() => expect(sent).toEqual([{ coins: ["SOL", "BTC"], market_types: ["spot"], since: "2024-01-01" }]));
});

test("users who are not admins are sent back to the home", async () => {
  fakeApi({ "GET /api/auth/me": { status: 200, body: { ...admin, role: "observer" } } });
  renderApp();

  expect(await screen.findByText("Ruolo: osservatore")).toBeInTheDocument();
});
