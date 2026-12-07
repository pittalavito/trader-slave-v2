import { COINS, type ImportCoinType, type MarketType } from "../../market/models/marketModels";
import type { CostProfileRequest, CostProfileResponse } from "../models/costProfileModels";

/** Highest fee or slippage accepted, in %: above it is surely a typing mistake (the backend refuses it too). */
const MAX_PERCENT = 10;

/** One coin row of the form: slippage in % (empty = the profile default), quantity step and minimum. */
export type CoinDraft = { slippage: string; step: string; minimum: string };

/** The profile as the person types it: fees and slippages in % (0,05 = 0.05%), decimals with comma or dot. */
export type ProfileDraft = {
  name: string;
  marketType: MarketType;
  makerFee: string;
  takerFee: string;
  defaultSlippage: string;
  coins: Record<ImportCoinType, CoinDraft>;
  note: string;
};

function number(text: string): number {
  return text.trim() === "" ? Number.NaN : Number(text.trim().replace(",", "."));
}

/** "0.0005" (fraction) -> "0.05" (%), without the float noise of 0.0007 * 100. */
export function toPercent(fraction: string): string {
  return String(Number((Number(fraction) * 100).toPrecision(12)));
}

/** "0,05" (%) -> "0.0005" (fraction). */
export function toFraction(percent: string): string {
  return String(Number((number(percent) / 100).toPrecision(12)));
}

export function emptyDraft(): ProfileDraft {
  const coins = Object.fromEntries(COINS.map((coin) => [coin, { slippage: "", step: "", minimum: "" }])) as Record<
    ImportCoinType,
    CoinDraft
  >;
  return { name: "", marketType: "perpetual", makerFee: "", takerFee: "", defaultSlippage: "", coins, note: "" };
}

export function toDraft(profile: CostProfileResponse): ProfileDraft {
  const draft = emptyDraft();
  for (const coin of COINS) {
    const slippage = profile.slippages[coin];
    const rule = profile.quantity_rules[coin];
    draft.coins[coin] = { slippage: slippage ? toPercent(slippage) : "", step: rule?.step ?? "", minimum: rule?.minimum ?? "" };
  }
  return {
    ...draft,
    name: profile.name,
    marketType: profile.market_type,
    makerFee: toPercent(profile.maker_fee),
    takerFee: toPercent(profile.taker_fee),
    defaultSlippage: toPercent(profile.default_slippage),
    note: profile.note ?? "",
  };
}

function isPercent(text: string): boolean {
  const value = number(text);
  return value >= 0 && value <= MAX_PERCENT;
}

function isCoinValid(coin: CoinDraft): boolean {
  const hasRule = coin.step.trim() !== "" || coin.minimum.trim() !== "";
  const isRuleValid = !hasRule || (number(coin.step) > 0 && number(coin.minimum) > 0);
  return (coin.slippage.trim() === "" || isPercent(coin.slippage)) && isRuleValid;
}

/** True when every field holds a valid value; step and minimum of a coin go together or stay both empty. */
export function isDraftValid(draft: ProfileDraft): boolean {
  const fees = [draft.makerFee, draft.takerFee, draft.defaultSlippage].every(isPercent);
  return draft.name.trim() !== "" && fees && COINS.every((coin) => isCoinValid(draft.coins[coin]));
}

/** The request for the backend: fractions, and only the coins that have a value. */
export function toRequest(draft: ProfileDraft): CostProfileRequest {
  const slippages: Record<string, string> = {};
  const rules: Record<string, { step: string; minimum: string }> = {};
  for (const coin of COINS) {
    const row = draft.coins[coin];
    if (row.slippage.trim() !== "") slippages[coin] = toFraction(row.slippage);
    if (row.step.trim() !== "") rules[coin] = { step: String(number(row.step)), minimum: String(number(row.minimum)) };
  }
  return {
    name: draft.name.trim(),
    market_type: draft.marketType,
    maker_fee: toFraction(draft.makerFee),
    taker_fee: toFraction(draft.takerFee),
    default_slippage: toFraction(draft.defaultSlippage),
    slippages,
    quantity_rules: rules,
    note: draft.note.trim() === "" ? null : draft.note.trim(),
  };
}
