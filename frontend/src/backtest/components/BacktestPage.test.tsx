import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import "../../i18n";
import userEvent from "@testing-library/user-event";
import { fakeApi, renderApp } from "../../test-utils";
import { nearestTrade, tradeMarkers, tradeNumbers } from "../helpers/tradeMarkers";
import { admin, launchLists, report, run, trade } from "./backtestFixtures";
import type { CandlesProps } from "./TradeCandles";

// The canvas charts do not run in jsdom: these stand-ins show what they would draw.
vi.mock("./TradeCandles", () => ({
  TradeCandles: ({ markers, selected }: CandlesProps) => (
    <div data-testid="trade-chart">
      markers {markers.map((m) => m.text).join(",")} · selected {selected?.id ?? "none"}
    </div>
  ),
}));
vi.mock("./EquityChart", () => ({ EquityChart: () => <div data-testid="equity-chart" /> }));

beforeEach(() => window.history.pushState({}, "", "/backtest"));
afterEach(() => vi.unstubAllGlobals());

test("the runs list opens a report with its numbers, data notes and the trade with its signal", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/backtest/runs": { status: 200, body: [run(), run({ id: 4, name: "In corso", status: "running", final_equity: null })] },
    "GET /api/backtest/runs/3": { status: 200, body: report },
    "GET /api/market/7/candles": { status: 200, body: [] },
  });
  renderApp();

  const row = (await screen.findByText("Pattern su SOL")).closest("tr") as HTMLElement;
  expect(within(row).getByText("+8,4%")).toBeInTheDocument();
  expect(within(row).getByText(/slittamento x2/)).toBeInTheDocument();
  expect(screen.getByText("1 in corso")).toBeInTheDocument();

  await userEvent.click(within(row).getByRole("button", { name: "Report" }));
  expect(await screen.findByText("Media vinta / persa")).toBeInTheDocument();
  expect(screen.getAllByText("-4,2%").length).toBeGreaterThan(0);
  expect(screen.getByText(/SOL\/USDT: 12 minuti senza candela/)).toBeInTheDocument();
  expect(screen.getByText("Rilancia uguale")).toBeInTheDocument();
  expect(screen.queryByText("4476")).not.toBeInTheDocument();
  expect(screen.queryByTestId("trade-chart")).not.toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "Perché si chiudono e perché non entrano" }));
  expect(screen.getByText("-1,9%")).toBeInTheDocument();
  expect(screen.getByText("4476")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Grafico delle operazioni" }));
  expect(screen.getByTestId("trade-chart")).toHaveTextContent("markers L1,X1 · selected none");

  await userEvent.click(screen.getByRole("button", { name: /L1 pattern 5m/ }));
  expect(await screen.findByText("Operazione 1: long su SOL")).toBeInTheDocument();
  expect(screen.getByText("Hammer confirmed by a green candle")).toBeInTheDocument();
  expect(screen.getByTestId("trade-chart")).toHaveTextContent("selected 21");
  expect(window.location.search).toContain("trade=21");
});

test("a new backtest is sent with fractions and the slippage multiplier", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/backtest/runs": { status: 200, body: [] },
    ...launchLists,
    "POST /api/backtest/runs": () => ({ status: 201, body: report }),
    "GET /api/backtest/runs/3": { status: 200, body: report },
    "GET /api/market/7/candles": { status: 200, body: [] },
  });
  const fetchMock = globalThis.fetch as unknown as { mock: { calls: [Request][] } };
  window.history.pushState({}, "", "/backtest?tab=new");
  renderApp();

  await userEvent.type(await screen.findByLabelText(/^Nome/), "Prova");
  await userEvent.type(screen.getByLabelText(/^Da/), "2025-03-01");
  await userEvent.click(screen.getByRole("textbox", { name: "Strategia" }));
  await userEvent.click(await screen.findByRole("option", { name: "pattern", hidden: true }));
  const stopLoss = await screen.findByRole("textbox", { name: /^Stop loss/ });
  expect(stopLoss).toHaveValue("1.75%");
  await userEvent.clear(stopLoss);
  await userEvent.type(stopLoss, "2");
  await userEvent.click(screen.getByLabelText("SOL/USDT perpetui"));
  await userEvent.click(screen.getByRole("textbox", { name: /Slittamento/ }));
  await userEvent.click(await screen.findByRole("option", { name: "Doppio (x2)", hidden: true }));
  await userEvent.click(screen.getByRole("button", { name: "Lancia il backtest" }));
  await userEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Lancia il backtest" }));

  await screen.findByText("Media vinta / persa");
  const post = fetchMock.mock.calls.map(([request]) => request).find((request) => request.method === "POST");
  const sent = (await post?.clone().json()) as Record<string, unknown>;
  expect(sent).toMatchObject({
    name: "Prova",
    period_start: "2025-03-01",
    cost_profile_id: 1,
    slippage_multiplier: "2",
    daily_loss_limit: "0.05",
    strategies: [
      {
        strategy: "pattern",
        capital_share: "1",
        risk_per_trade: "0.01",
        daily_loss_limit: "0.03",
        params: { stop_loss: "0.02", window: "72" },
        market_ids: [7],
      },
    ],
  });
});

test("markers and the nearest trade of a click", () => {
  const numbers = tradeNumbers([trade]);
  const markers = tradeMarkers([trade], numbers, 300);
  expect(markers.map((m) => [m.text, m.markerType])).toEqual([
    ["L1", "long"],
    ["X1", "exit"],
  ]);
  const entry = Date.parse(trade.opened_at) / 1000;
  expect(nearestTrade(markers, entry + 600, 300)).toBe(21);
  expect(nearestTrade(markers, entry - 3600, 300)).toBeNull();
});
