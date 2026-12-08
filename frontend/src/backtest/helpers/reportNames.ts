import type { TFunction } from "i18next";
import { formatPercent } from "../../shared/format";
import type { ReportResponse, StrategySpecResponse } from "../models/backtestModels";

/** The symbol of a market of the report, "-" when unknown. */
export function marketName(report: ReportResponse, marketId: number | null): string {
  return report.markets.find((market) => market.id === marketId)?.symbol ?? "-";
}

/** "pattern 5m" for a strategy of the report, "-" when unknown. */
export function strategyName(report: ReportResponse, runStrategyId: number | null): string {
  const item = report.strategies.find((strategy) => strategy.run_strategy_id === runStrategyId);
  return item ? `${item.strategy} ${item.timeframe}` : "-";
}

/** The parameters a strategy ran with, e.g. "Stop loss 1.75% · Candele analizzate 72". */
export function paramsText(params: Record<string, string>, spec: StrategySpecResponse | undefined, t: TFunction, language: string): string {
  return Object.entries(params)
    .map(([key, value]) => {
      const isFraction = spec?.params.find((param) => param.key === key)?.value_type === "fraction";
      const shown = isFraction ? formatPercent(value, language, false, 2) : value;
      return `${t(`backtest.params.${key}`, { defaultValue: key })} ${shown}`;
    })
    .join(" · ");
}
