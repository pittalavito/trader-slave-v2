import type { ReportResponse, RunResponse, TradeResponse } from "../models/backtestModels";

// Data shared by the Backtest page tests: one finished run with one trade, and what the new backtest form reads.

export const admin = { id: 1, email: "admin@example.com", role: "admin" };

export function run(overrides: Partial<RunResponse> = {}): RunResponse {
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

export const trade: TradeResponse = {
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

export const metrics = {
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

export const report: ReportResponse = {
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
  config: {
    period_start: "2025-03-01",
    period_end: "2025-03-31",
    starting_capital: "10000",
    currency: "USDT",
    cost_profile_id: 1,
    cost_profile_name: "Binance perpetual",
    maker_fee: "0.0002",
    taker_fee: "0.0005",
    default_slippage: "0.0008",
    slippage_multiplier: "2",
    leverage_cap: "3",
    daily_loss_limit: "0.05",
    max_open_positions: 5,
    code_version: "a90acfd1b2c3",
    strategies: [
      {
        strategy: "pattern",
        timeframe: "5m",
        capital_share: "1",
        risk_per_trade: "0.01",
        leverage: "2",
        daily_loss_limit: "0.03",
        params: { stop_loss: "0.0175", window: "72" },
        market_ids: [7],
      },
    ],
  },
};

/** What the new backtest form reads: one perpetual cost profile, the pattern strategy, one SOL market. */
export const launchLists = {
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
};
