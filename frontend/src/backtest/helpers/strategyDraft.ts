import type { Timeframe } from "../../market/models/chartModels";
import type { StrategyParamResponse, StrategyRequest, StrategySpecResponse } from "../models/backtestModels";

/** Parameter values as the person types them: fractions in % (1.75 = 0.0175), integers as they are. */
export type ParamValues = Record<string, number | "">;

/** One strategy of the form, with percentages as the person types them (1 = 1%). */
export type StrategyDraft = {
  strategy: string | null;
  timeframe: Timeframe;
  share: number;
  risk: number;
  leverage: string;
  brake: number | "";
  marketIds: number[];
  params: ParamValues;
};

export function newStrategy(share: number): StrategyDraft {
  return { strategy: null, timeframe: "5m", share, risk: 1, leverage: "1", brake: 3, marketIds: [], params: {} };
}

/** 1.75 (%) -> "0.0175", without the float noise of 1.1 / 100. */
export function fraction(percent: number): string {
  return String(Number((percent / 100).toPrecision(12)));
}

/** A parameter value as the form shows it: "0.0175" -> 1.75 for fractions, "72" -> 72 for integers. */
export function shownValue(param: StrategyParamResponse, value: string): number {
  return param.value_type === "fraction" ? Number((Number(value) * 100).toPrecision(12)) : Number(value);
}

/** Every parameter of the strategy at its default value. */
export function defaultParams(spec: StrategySpecResponse | undefined): ParamValues {
  return Object.fromEntries((spec?.params ?? []).map((param) => [param.key, shownValue(param, param.default)]));
}

export function isParamValid(param: StrategyParamResponse, value: number | "" | undefined): boolean {
  if (value === "" || value === undefined) return false;
  const isWhole = param.value_type === "fraction" || Number.isInteger(value);
  return isWhole && value >= shownValue(param, param.minimum) && value <= shownValue(param, param.maximum);
}

function toParams(spec: StrategySpecResponse | undefined, values: ParamValues): Record<string, string> {
  const entries = (spec?.params ?? []).map((param) => {
    const value = Number(values[param.key]);
    return [param.key, param.value_type === "fraction" ? fraction(value) : String(value)];
  });
  return Object.fromEntries(entries);
}

export function toStrategy(draft: StrategyDraft, spec: StrategySpecResponse | undefined, isSpot: boolean): StrategyRequest {
  return {
    strategy: draft.strategy ?? "",
    timeframe: draft.timeframe,
    capital_share: fraction(draft.share),
    risk_per_trade: fraction(draft.risk),
    leverage: isSpot ? "1" : draft.leverage,
    daily_loss_limit: draft.brake === "" ? null : fraction(draft.brake),
    params: toParams(spec, draft.params),
    market_ids: draft.marketIds,
  };
}

/** A strategy is ready when it has a name, a share, at least one market and every parameter in range. */
export function isStrategyValid(draft: StrategyDraft, spec: StrategySpecResponse | undefined): boolean {
  const areParamsValid = (spec?.params ?? []).every((param) => isParamValid(param, draft.params[param.key]));
  return Boolean(draft.strategy) && draft.marketIds.length > 0 && draft.share > 0 && areParamsValid;
}
