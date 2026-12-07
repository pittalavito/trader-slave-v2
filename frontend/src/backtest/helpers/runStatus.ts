import type { RunResponse } from "../models/backtestModels";

/** True while the run is waiting in the queue or running. */
export function isRunActive(run: RunResponse): boolean {
  return run.status === "queued" || run.status === "running";
}

/** Result of a finished run as a fraction of its capital, e.g. 0.084. */
export function runReturn(run: RunResponse): number | null {
  return run.final_equity === null ? null : (Number(run.final_equity) - Number(run.starting_capital)) / Number(run.starting_capital);
}

/** The period end is excluded (midnight after the last day): the page shows the last day. */
export function lastDay(periodEnd: string | null): string | null {
  return periodEnd === null ? null : new Date(new Date(periodEnd).getTime() - 1000).toISOString();
}
