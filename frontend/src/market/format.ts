import type { TFunction } from "i18next";
import type { ImportJob } from "./queries";

export function formatNumber(value: number, language: string): string {
  return new Intl.NumberFormat(language).format(value);
}

export function formatDateTime(value: string | null, language: string): string {
  if (!value) return "-";
  return new Intl.DateTimeFormat(language, { dateStyle: "short", timeStyle: "short" }).format(new Date(value));
}

export function formatDate(value: string | null, language: string): string {
  if (!value) return "-";
  return new Intl.DateTimeFormat(language, { dateStyle: "medium", timeZone: "UTC" }).format(new Date(value));
}

/** "SOL, BTC · spot, perpetui · dal 1 dic 2025" */
export function describeRequest(job: ImportJob, t: TFunction, language: string): string {
  const types = job.request.market_types.map((type) => t(`market.types.${type}`)).join(", ");
  return `${job.request.coins.join(", ")} · ${types} · ${t("market.since", { date: formatDate(job.request.since, language) })}`;
}
