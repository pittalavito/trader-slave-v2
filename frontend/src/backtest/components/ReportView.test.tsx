import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import "../../i18n";
import { fakeApi, renderApp } from "../../test-utils";
import type { ReportResponse } from "../models/backtestModels";
import { admin, launchLists, report, run, trade } from "./backtestFixtures";

vi.mock("./TradeCandles", () => ({ TradeCandles: () => <div data-testid="trade-chart" /> }));
vi.mock("./EquityChart", () => ({ EquityChart: () => <div data-testid="equity-chart" /> }));

beforeEach(() => window.history.pushState({}, "", "/backtest?run=3"));
afterEach(() => vi.unstubAllGlobals());

/** A report with 30 trades, one a day from 1 March: trade 30 is the newest. */
function manyTrades(): ReportResponse {
  const trades = Array.from({ length: 30 }, (_, index) => ({
    ...trade,
    id: 100 + index,
    opened_at: `2025-03-${String(index + 1).padStart(2, "0")}T10:00:00Z`,
  }));
  return { ...report, trades };
}

test("trades come newest first, 25 per page, with a page size to choose", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/backtest/runs": { status: 200, body: [run()] },
    "GET /api/backtest/runs/3": { status: 200, body: manyTrades() },
  });
  renderApp();

  await userEvent.click(await screen.findByRole("button", { name: "Operazioni (30)" }));
  expect(screen.getByText("Da 1 a 25 di 30, le più recenti prima")).toBeInTheDocument();
  const firstRow = () => within(screen.getByRole("columnheader", { name: "#" }).closest("table") as HTMLElement).getAllByRole("row")[1];
  expect(within(firstRow()).getByText("L30")).toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "2" }));
  expect(screen.getByText("Da 26 a 30 di 30, le più recenti prima")).toBeInTheDocument();
  expect(within(firstRow()).getByText("L5")).toBeInTheDocument();

  await userEvent.click(screen.getByRole("textbox", { name: "Operazioni per pagina" }));
  await userEvent.click(await screen.findByRole("option", { name: "50 per pagina", hidden: true }));
  expect(screen.getByText("Da 1 a 30 di 30, le più recenti prima")).toBeInTheDocument();
});

test("run again as is asks a name and opens the new run", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/backtest/runs": { status: 200, body: [run()] },
    "GET /api/backtest/runs/3": { status: 200, body: report },
    "POST /api/backtest/runs/3/rerun": { status: 201, body: { id: 9 } },
    "GET /api/backtest/runs/9": { status: 200, body: { ...report, run: run({ id: 9, name: "Di nuovo", status: "queued" }) } },
  });
  const fetchMock = globalThis.fetch as unknown as { mock: { calls: [Request][] } };
  renderApp();

  expect(await screen.findByText("Binance perpetual: commissioni maker 0,02% / taker 0,05%, slittamento base 0,08%")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Rilancia uguale" }));
  const dialog = await screen.findByRole("dialog");
  const name = within(dialog).getByLabelText(/^Nome/);
  expect(name).toHaveValue("Pattern su SOL (rilancio)");
  await userEvent.clear(name);
  await userEvent.type(name, "Di nuovo");
  await userEvent.click(within(dialog).getByRole("button", { name: "Rilancia uguale" }));

  expect(await screen.findByRole("heading", { name: "Di nuovo" })).toBeInTheDocument();
  expect(window.location.search).toContain("run=9");
  const post = fetchMock.mock.calls.map(([request]) => request).find((request) => request.method === "POST");
  expect(await post?.clone().json()).toEqual({ name: "Di nuovo" });
});

test("run again with changes opens the form filled with the run settings", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/backtest/runs": { status: 200, body: [run()] },
    "GET /api/backtest/runs/3": { status: 200, body: report },
    ...launchLists,
  });
  renderApp();

  await userEvent.click(await screen.findByRole("button", { name: "Rilancia cambiando" }));
  expect(await screen.findByLabelText(/^Nome/)).toHaveValue("Pattern su SOL (rilancio)");
  expect(window.location.search).toContain("from=3");
  expect(screen.getByLabelText(/^Da/)).toHaveValue("2025-03-01");
  expect(screen.getByLabelText(/^A \(compreso\)/)).toHaveValue("2025-03-31");
  expect(screen.getByRole("textbox", { name: /^Stop loss/ })).toHaveValue("1.75%");
  expect(screen.getByLabelText("SOL/USDT perpetui")).toBeChecked();
  expect(screen.getByRole("textbox", { name: /Slittamento/ })).toHaveValue("Doppio (x2)");
});
