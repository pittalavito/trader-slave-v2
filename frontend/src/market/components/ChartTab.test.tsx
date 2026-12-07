import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import "../../i18n";
import userEvent from "@testing-library/user-event";
import type { Band, ChartPoint, Marker } from "../../shared/CandleChart";
import { fakeApi, renderApp } from "../../test-utils";
import type { AnomalyResponse, CandleResponse } from "../models/chartModels";

// The canvas chart does not run in jsdom: this stand-in shows what it would draw.
vi.mock("../../shared/CandleChart", () => ({
  CandleChart: ({ points, markers, bands }: { points: ChartPoint[]; markers: Marker[]; bands: Band[] }) => (
    <div data-testid="chart">
      {points.length} points · {points.filter((point) => !("open" in point)).length} empty · markers {markers.map((m) => m.label).join(",")}{" "}
      · bands {bands.map((b) => b.label).join(",")}
    </div>
  ),
}));

const admin = { id: 1, email: "admin@example.com", role: "admin" };

const summary = [
  {
    market_id: 7,
    source: "binance",
    market_type: "spot",
    symbol: "SOL/USDT",
    first_time: "2026-11-01T00:00:00Z",
    last_time: "2026-11-01T05:00:00Z",
    candles: 5,
    gaps_to_review: 1,
    suspicious_to_review: 1,
    locked_until: null,
  },
];

function candle(openTime: string): CandleResponse {
  return { open_time: openTime, open: "100", high: "101", low: "99", close: "100.5", volume: "3", approximated: false };
}

const gap: AnomalyResponse = {
  id: 11,
  anomaly_type: "gap",
  status: "to_review",
  start_time: "2026-11-01T02:00:00Z",
  end_time: "2026-11-01T03:59:00Z",
  details: { missing_minutes: 120 },
  note: null,
};

const odd: AnomalyResponse = {
  id: 12,
  anomaly_type: "suspicious",
  status: "to_review",
  start_time: "2026-11-01T04:00:00Z",
  end_time: "2026-11-01T04:00:00Z",
  details: { open: "100", high: "130", low: "99", close: "100", volume: "3", previous_close: "100" },
  note: null,
};

beforeEach(() => window.history.pushState({}, "", "/market-data?tab=chart&market=7&timeframe=1h"));
afterEach(() => vi.unstubAllGlobals());

test("the chart shows candles with gaps left empty and the anomalies to decide", async () => {
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/summary": { status: 200, body: summary },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/7/candles": {
      status: 200,
      body: ["00", "01", "04", "05"].map((hour) => candle(`2026-11-01T${hour}:00:00Z`)),
    },
    "GET /api/market/7/anomalies": { status: 200, body: { items: [gap, odd], total: 2 } },
  });
  renderApp();

  expect(await screen.findByDisplayValue("SOL/USDT spot")).toBeInTheDocument(); // the market chosen in the address
  expect(await screen.findByTestId("chart")).toHaveTextContent("6 points · 2 empty · markers S1 · bands B1");
  expect(screen.getByText("120 minuti mancanti")).toBeInTheDocument();
  expect(screen.getByText("Chiusura 0.0% sulla precedente, minimo 99, massimo 130")).toBeInTheDocument();
});

test("a selected gap is filled with an optional note", async () => {
  const sent: unknown[] = [];
  fakeApi({
    "GET /api/auth/me": { status: 200, body: admin },
    "GET /api/market/summary": { status: 200, body: summary },
    "GET /api/market/imports": { status: 200, body: [] },
    "GET /api/market/7/candles": { status: 200, body: [candle("2026-11-01T00:00:00Z")] },
    "GET /api/market/7/anomalies": { status: 200, body: { items: [gap], total: 1 } },
  });
  const fakeFetch = vi.mocked(globalThis.fetch);
  const answer = fakeFetch.getMockImplementation();
  fakeFetch.mockImplementation(async (input) => {
    const req = input as Request;
    if (req.method === "POST") {
      sent.push([new URL(req.url).pathname, await req.clone().json()]);
      return new Response(JSON.stringify({ ...gap, status: "filled" }), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    return answer ? answer(input) : new Response(null, { status: 404 });
  });
  renderApp();

  await userEvent.click(await screen.findByText("B1 · Buco"));
  const note = await screen.findByLabelText("Nota (facoltativa)");
  await userEvent.type(note, "manutenzione");
  await userEvent.click(screen.getByRole("button", { name: "Riempi" }));

  await vi.waitFor(() => expect(sent).toEqual([["/api/market/anomalies/11/fill", { note: "manutenzione" }]]));
  expect(within(screen.getByRole("radiogroup", { name: "Timeframe" })).getByLabelText("1h")).toBeChecked();
});
