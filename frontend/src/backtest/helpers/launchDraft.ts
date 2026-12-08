import type { CostProfileResponse } from "../../costProfiles/models/costProfileModels";
import type { RunConfigResponse, StrategyConfigResponse, StrategySpecResponse } from "../models/backtestModels";
import { newStrategy, type ParamValues, type StrategyDraft, shownValue } from "./strategyDraft";

/** The whole launch form as the person fills it, with percentages as typed (1 = 1%). */
export type LaunchDraft = {
  name: string;
  start: string;
  end: string;
  capital: number | string;
  profileId: string | null;
  slippage: string;
  items: StrategyDraft[];
  portfolioBrake: number | "";
  maxPositions: number | "";
};

/** "0.0175" -> 1.75, without the float noise of 0.0175 * 100. */
function percent(value: string): number {
  return Number((Number(value) * 100).toPrecision(12));
}

/** Yesterday as YYYY-MM-DD: a backtest must end before today. */
function yesterday(): string {
  return new Date(Date.now() - 86_400_000).toISOString().slice(0, 10);
}

/** An empty form: today's suggested values, the first cost profile, one strategy on the whole capital. */
export function emptyDraft(profiles: CostProfileResponse[]): LaunchDraft {
  return {
    name: "",
    start: "",
    end: yesterday(),
    capital: 10000,
    profileId: profiles[0] ? String(profiles[0].id) : null,
    slippage: "1",
    items: [newStrategy(100)],
    portfolioBrake: 5,
    maxPositions: 5,
  };
}

function paramsOf(item: StrategyConfigResponse, spec: StrategySpecResponse | undefined): ParamValues {
  return Object.fromEntries(
    Object.entries(item.params).map(([key, value]) => {
      const param = spec?.params.find((candidate) => candidate.key === key);
      return [key, param ? shownValue(param, value) : Number(value)];
    }),
  );
}

/** The form filled with the settings of a run, to launch it again changing something. */
export function draftFromConfig(config: RunConfigResponse, name: string, specs: StrategySpecResponse[]): LaunchDraft {
  return {
    name,
    start: config.period_start ?? "",
    end: config.period_end ?? yesterday(),
    capital: Number(config.starting_capital),
    profileId: config.cost_profile_id === null ? null : String(config.cost_profile_id),
    slippage: String(Number(config.slippage_multiplier)),
    items: config.strategies.map((item) => ({
      strategy: item.strategy,
      timeframe: item.timeframe,
      share: percent(item.capital_share),
      risk: percent(item.risk_per_trade),
      leverage: String(Number(item.leverage)),
      brake: item.daily_loss_limit === null ? "" : percent(item.daily_loss_limit),
      marketIds: item.market_ids,
      params: paramsOf(
        item,
        specs.find((spec) => spec.name === item.strategy),
      ),
    })),
    portfolioBrake: config.daily_loss_limit === null ? "" : percent(config.daily_loss_limit),
    maxPositions: config.max_open_positions ?? "",
  };
}
