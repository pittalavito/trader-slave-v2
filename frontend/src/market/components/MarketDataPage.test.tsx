import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import "../../i18n";
import userEvent from "@testing-library/user-event";
import { fakeApi, renderApp } from "../../test-utils";
import type { ImportJobResponse, MarketImportRequest, MarketSummaryResponse } from "../models/marketModels";

const admin = { id: 1, email: "admin@example.com", role: "admin" };

const request: MarketImportRequest = { coins: ["SOL", "BTC", "ETH"], market_types: ["spot", "perpetual"], since: "2025-12-01" };

function job(overrides: Partial<ImportJobResponse>): ImportJobResponse {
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
          locked_until: null,
        },
      ],
    },
  });
  renderApp();

  expect(await screen.findByRole("heading", { name: "Dati di mercato" })).toBeInTheDocument();
  expect(screen.getByText(/^Caricamento in corso: /)).toBeInTheDocument(); // banner on the Markets tab
  expect(screen.getByRole("link", { name: "SOL/USDT spot" })).toBeInTheDocument();
  expect(screen.getByText("In caricamento")).toBeInTheDocument(); // the running import covers SOL spot
  expect(screen.getByRole("tab", { name: /Caricamenti/ })).toHaveTextContent("1"); // one import active
  expect(screen.getByRole("tab", { name: /Grafico/ })).toHaveTextContent("2"); // two anomalies to review

  await userEvent.click(screen.getByRole("tab", { name: /Caricamenti/ }));
  expect(await screen.findByText("Mercato 1 di 6 (SOL/USDT spot) · mese 7 di 13 (2026-06)")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Ferma" })).toBeInTheDocument();
  expect(screen.getAllByText("finito").length).toBe(1);
});

test("the form sends coins, markets and start date", async () => {
  window.history.pushState({}, "", "/market-data?tab=imports");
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

  const form = (await screen.findByRole("heading", { name: "Nuovo caricamento" })).closest(".mantine-Paper-root") as HTMLElement;
  expect(within(form).getByRole("button", { name: "Avvia caricamento" })).toBeDisabled(); // nothing chosen at the start
  await pick(form, "Token", ["SOL", "BTC"]);
  await pick(form, "Mercati", ["spot"]);
  const since = within(form).getByLabelText(/Data di inizio/);
  await userEvent.clear(since);
  await userEvent.type(since, "2024-01-01");
  await userEvent.click(within(form).getByRole("button", { name: "Avvia caricamento" }));
  const dialog = await screen.findByRole("dialog");
  expect(dialog).toHaveTextContent("Al massimo"); // the estimate is shown before starting
  await userEvent.click(within(dialog).getByRole("button", { name: "Avvia caricamento" }));

  await vi.waitFor(() => expect(sent).toEqual([{ coins: ["SOL", "BTC"], market_types: ["spot"], since: "2024-01-01" }]));
});

test("users who are not admins are sent back to the home", async () => {
  fakeApi({ "GET /api/auth/me": { status: 200, body: { ...admin, role: "observer" } } });
  renderApp();

  expect(await screen.findByText("Ruolo: osservatore")).toBeInTheDocument();
});

function market(overrides: Partial<MarketSummaryResponse>): MarketSummaryResponse {
  return {
    market_id: 1,
    source: "binance",
    market_type: "spot",
    symbol: "SOL/USDT",
    first_time: "2025-12-01T00:00:00Z",
    last_time: "2026-11-30T23:59:00Z",
    candles: 525600,
    gaps_to_review: 0,
    suspicious_to_review: 0,
    locked_until: null,
    ...overrides,
  };
}

test("each market shows its stage and only its next action", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/summary": {
      status: 200,
      body: [
        market({ market_id: 1, gaps_to_review: 2, suspicious_to_review: 1 }),
        market({ market_id: 2, market_type: "perpetual" }),
        market({ market_id: 3, symbol: "BTC/USDT", locked_until: "2026-12-01T00:00:00Z" }),
      ],
    },
  });
  renderApp();

  const rows = (await screen.findAllByRole("row")).slice(1);
  expect(rows[0]).toHaveTextContent("Da controllare (3 anomalie)");
  expect(
    within(rows[0])
      .getAllByRole("button")
      .map((b) => b.textContent),
  ).toEqual(["Controlla"]);
  expect(rows[1]).toHaveTextContent("Controllato");
  expect(
    within(rows[1])
      .getAllByRole("button")
      .map((b) => b.textContent),
  ).toEqual(["Blocca"]);
  expect(rows[2]).toHaveTextContent("Bloccato fino al");
  expect(
    within(rows[2])
      .getAllByRole("button")
      .map((b) => b.textContent),
  ).toEqual(["Aggiorna"]);
});

test("locked markets and a full queue keep the form from starting", async () => {
  window.history.pushState({}, "", "/market-data?tab=imports");
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/summary": { status: 200, body: [market({ locked_until: "2026-12-01T00:00:00Z" })] },
  });
  renderApp();

  const form = (await screen.findByRole("heading", { name: "Nuovo caricamento" })).closest(".mantine-Paper-root") as HTMLElement;
  await pick(form, "Token", ["SOL"]);
  await pick(form, "Mercati", ["spot"]);
  expect(await screen.findByText(/Già bloccati, si aggiornano dalla tabella: SOL\/USDT spot/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Avvia caricamento" })).toBeDisabled();
});

test("unlocking is in the Settings tab, collapsed at the start, with a confirmation", async () => {
  const unlocked: string[] = [];
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/summary": { status: 200, body: [market({ locked_until: "2026-12-01T00:00:00Z" })] },
    "POST /api/market/1/unlock": () => {
      unlocked.push("1");
      return { status: 200, body: { market_id: 1, locked_until: null } };
    },
  });
  renderApp();

  await userEvent.click(await screen.findByRole("tab", { name: "Impostazioni" }));
  await userEvent.click(await screen.findByRole("button", { name: "Storici bloccati" }));
  await userEvent.click(await screen.findByRole("button", { name: "Sblocca storico" }));
  await userEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Sblocca storico" }));

  await vi.waitFor(() => expect(unlocked).toEqual(["1"]));
});

test("markets can be searched and filtered by stage, and the filters stay in the address", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/summary": {
      status: 200,
      body: [
        market({ market_id: 1, gaps_to_review: 1 }),
        market({ market_id: 2, market_type: "perpetual" }),
        market({ market_id: 3, symbol: "BTC/USDT" }),
      ],
    },
  });
  renderApp();

  await userEvent.type(await screen.findByRole("textbox", { name: "Cerca un mercato (es. SOL)" }), "sol");
  expect((await screen.findAllByRole("row")).slice(1).map((row) => row.querySelector("a")?.textContent)).toEqual([
    "SOL/USDT spot",
    "SOL/USDT perpetui",
  ]);
  await userEvent.click(screen.getByRole("radio", { name: "Controllati 2" }));
  expect(screen.getAllByRole("row").slice(1)).toHaveLength(1);
  expect(window.location.search).toContain("stage=checked");
});

/** Chooses options in a multi-select of the form, as a person would: open the list, click each option. */
async function pick(form: HTMLElement, label: string, options: string[]) {
  for (const option of options) {
    await userEvent.click(within(form).getByRole("textbox", { name: label }));
    await userEvent.click(await screen.findByRole("option", { name: option, hidden: true }));
  }
}
