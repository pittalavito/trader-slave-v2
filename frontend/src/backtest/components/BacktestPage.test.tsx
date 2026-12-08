import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import "../../i18n";
import userEvent from "@testing-library/user-event";
import { fakeApi, renderApp } from "../../test-utils";
import { nearestTrade, tradeMarkers, tradeNumbers } from "../helpers/tradeMarkers";
import type { ReportResponse, RunResponse, TradeResponse } from "../models/backtestModels";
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

const admin = { id: 1, email: "admin@example.com", role: "admin" };

function run(overrides: Partial<RunResponse> = {}): RunResponse {
  return {
    id: 3,
    name: "Pattern su SOL",
    status: "finished",
    period_start: "2025-03-01T00:00:00Z",
    period_end: "2025-04-01T00:00:00Z",
    starting_capital: "10000",
    currency: "USDT",
    final_equity: "10840",
    strategies: ["pattern 5m"],
    slippage_multiplier: "2",
    progress_done: 31,
    progress_total: 31,
    progress_label: "2025-03-31",
    error: null,
    created_at: "2026-12-05T10:00:00Z",
    started_at: "2026-12-05T10:00:01Z",
    ended_at: "2026-12-05T10:02:00Z",
    ...overrides,
  };
}

const trade: TradeResponse = {
  id: 21,
  run_strategy_id: 5,
  market_id: 7,
  direction: "long",
  quantity: "20.9",
  leverage: "2",
  entry_price: "99.72",
  exit_price: "99.26",
  stop_price: "97.52",
  entry_reason: "Hammer confirmed by a green candle",
  close_reason: "signal",
  opened_at: "2025-03-12T10:05:00Z",
  closed_at: "2025-03-12T13:25:00Z",
  fees: "2",
  funding: "0.5",
  slippage: "1",
  net_pnl: "-10",
};

const metrics = {
  final_equity: "10840",
  net_pnl: "840",
  total_return: "0.084",
  buy_hold_return: "0.031",
  trades: 1,
  winning_trades: 0,
  win_rate: "0",
  average_win: null,
  average_loss: "-10",
  profit_factor: null,
  max_drawdown: "0.042",
  longest_recovery_hours: 72,
  liquidations: 0,
  costs: { fees: "2", funding: "0.5", slippage: "1" },
};

const report: ReportResponse = {
  run: run(),
  metrics,
  strategies: [
    {
      run_strategy_id: 5,
      strategy: "pattern",
      timeframe: "5m",
      market_ids: [7],
      params: { stop_loss: "0.0175" },
      metrics,
      first_cycle: "2025-03-01T00:00:00Z",
    },
  ],
  markets: [{ id: 7, symbol: "SOL/USDT", market_type: "perpetual" }],
  missing_minutes: { "7": 12 },
  close_reasons: [{ close_reason: "stop", trades: 4, wins: 0, net_pnl: "-120", average_move: "-0.019" }],
  blocked_reasons: [{ reason: "Daily loss brake of the strategy: no new entries until midnight UTC", count: 4476 }],
  equity: [],
  trades: [trade],
  events: [
    {
      id: 1,
      time: "2025-03-12T10:05:00Z",
      event_type: "signal",
      run_strategy_id: 5,
      market_id: 7,
      position_id: 21,
      reason: "long, stop 97.52",
      details: {},
    },
  ],
  is_events_cut: false,
};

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
  expect(screen.getByText("-1,9%")).toBeInTheDocument();
  expect(screen.getByText("4476")).toBeInTheDocument();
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
    "GET /api/cost-profiles": {
      status: 200,
      body: [
        {
          id: 1,
          name: "Binance perpetual",
          market_type: "perpetual",
          maker_fee: "0.0002",
          taker_fee: "0.0005",
          default_slippage: "0.0008",
          slippages: {},
          quantity_rules: {},
          note: null,
          updated_at: "2026-12-05T10:00:00Z",
        },
      ],
    },
    "GET /api/backtest/strategies": {
      status: 200,
      body: [
        {
          name: "pattern",
          params: [
            { key: "stop_loss", value_type: "fraction", default: "0.0175", minimum: "0.001", maximum: "0.2" },
            { key: "window", value_type: "integer", default: "72", minimum: "20", maximum: "500" },
          ],
        },
      ],
    },
    "GET /api/market/summary": {
      status: 200,
      body: [
        {
          market_id: 7,
          source: "binance",
          market_type: "perpetual",
          symbol: "SOL/USDT",
          first_time: "2025-01-01T00:00:00Z",
          last_time: "2025-06-01T00:00:00Z",
          candles: 100,
          gaps_to_review: 0,
          suspicious_to_review: 0,
          locked_until: null,
        },
      ],
    },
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
