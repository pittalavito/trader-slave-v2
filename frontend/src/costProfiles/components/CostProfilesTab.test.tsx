import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import "../../i18n";
import userEvent from "@testing-library/user-event";
import { fakeApi, renderApp } from "../../test-utils";
import { toFraction, toPercent } from "../helpers/profileDraft";
import type { CostProfileResponse } from "../models/costProfileModels";

const admin = { id: 1, email: "admin@example.com", role: "admin" };

const profile: CostProfileResponse = {
  id: 4,
  name: "Binance perpetual",
  market_type: "perpetual",
  maker_fee: "0.0002",
  taker_fee: "0.0005",
  default_slippage: "0.0005",
  slippages: { SOL: "0.0008" },
  quantity_rules: { SOL: { step: "1", minimum: "1" } },
  note: null,
  updated_at: "2026-12-05T10:00:00Z",
};

beforeEach(() => window.history.pushState({}, "", "/settings"));
afterEach(() => vi.unstubAllGlobals());

test("percentages and fractions convert without float noise", () => {
  expect(toPercent("0.0007")).toBe("0.07");
  expect(toFraction("0,07")).toBe("0.0007");
});

test("the admin edits a profile in percent and the backend gets fractions", async () => {
  const sent: { method: string; url: string; body: unknown }[] = [];
  fakeApi({ "GET /api/auth/me": { status: 200, body: admin }, "GET /api/cost-profiles": { status: 200, body: [profile] } });
  const fakeFetch = vi.mocked(globalThis.fetch);
  const answer = fakeFetch.getMockImplementation();
  fakeFetch.mockImplementation(async (input) => {
    const req = input as Request;
    if (req.method === "PUT") {
      sent.push({ method: req.method, url: new URL(req.url).pathname, body: await req.clone().json() });
      return new Response(JSON.stringify(profile), { status: 200, headers: { "Content-Type": "application/json" } });
    }
    return answer ? answer(input) : new Response(null, { status: 404 });
  });
  renderApp();

  const row = (await screen.findByText("Binance perpetual")).closest("tr") as HTMLElement;
  expect(within(row).getAllByText("0,05%")).toHaveLength(2); // taker fee and default slippage, from 0.0005
  await userEvent.click(row);

  const dialog = await screen.findByRole("dialog");
  const taker = within(dialog).getByLabelText("Commissione taker");
  expect(taker).toHaveValue("0.05");
  await userEvent.clear(taker);
  await userEvent.type(taker, "0,04");
  await userEvent.type(within(dialog).getByLabelText("Passo quantità BTC"), "0.001");
  expect(within(dialog).getByRole("button", { name: "Salva" })).toBeDisabled(); // a step without its minimum
  await userEvent.type(within(dialog).getByLabelText("Quantità minima BTC"), "0.001");
  await userEvent.click(within(dialog).getByRole("button", { name: "Salva" }));

  await vi.waitFor(() => expect(sent).toHaveLength(1));
  expect(sent[0].url).toBe("/api/cost-profiles/4");
  expect(sent[0].body).toMatchObject({
    taker_fee: "0.0004",
    maker_fee: "0.0002",
    slippages: { SOL: "0.0008" },
    quantity_rules: { SOL: { step: "1", minimum: "1" }, BTC: { step: "0.001", minimum: "0.001" } },
  });
});
