import type { TFunction } from "i18next";
import { ApiError } from "../api/client";
import { formatDate } from "../shared/format";
import type { ImportJob } from "./queries";

/** "SOL, BTC · spot, perpetui · dal 1 dic 2025" */
export function describeRequest(job: ImportJob, t: TFunction, language: string): string {
  const types = job.request.market_types.map((type) => t(`market.types.${type}`)).join(", ");
  return `${job.request.coins.join(", ")} · ${types} · ${t("market.since", { date: formatDate(job.request.since, language) })}`;
}

/** Message for a failed command: the backend error code when the page knows it, otherwise a generic one. */
export function errorText(error: unknown, t: TFunction): string | null {
  if (!error) return null;
  const code = error instanceof ApiError ? error.code : "unexpected_error";
  return (KNOWN_ERRORS as readonly string[]).includes(code)
    ? t(`market.errors.${code as KnownError}`)
    : t("market.errors.unexpected_error");
}

const KNOWN_ERRORS = [
  "since_in_future",
  "market_locked",
  "job_queue_full",
  "job_duplicate",
  "anomalies_to_review",
  "import_active",
  "market_empty",
  "gap_not_fillable",
  "unexpected_error",
] as const;
type KnownError = (typeof KNOWN_ERRORS)[number];
