export const BACKTEST_TABS = ["runs", "new"] as const;

export type BacktestTab = (typeof BACKTEST_TABS)[number];

/** What the Backtest page keeps in its address: open tab, the report on screen, the trade chosen on its chart and the run the new form copies. */
export type BacktestSearch = { tab?: BacktestTab; run?: number; trade?: number; from?: number };

function id(value: unknown): number | undefined {
  const number = Number(value);
  return value === undefined || value === "" || !Number.isInteger(number) ? undefined : number;
}

/** Reads the address safely: unknown or broken values are dropped instead of breaking the page. */
export function parseBacktestSearch(search: Record<string, unknown>): BacktestSearch {
  return {
    tab: BACKTEST_TABS.includes(search.tab as BacktestTab) ? (search.tab as BacktestTab) : undefined,
    run: id(search.run),
    trade: id(search.trade),
    from: id(search.from),
  };
}
