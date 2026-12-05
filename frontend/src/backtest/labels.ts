import type { TFunction } from "i18next";
import { ApiError } from "../api/client";

/** "+8,4%" from a fraction (0.084); "-" when there is no value. */
export function formatPercent(value: string | number | null | undefined, language: string, signed = true): string {
  if (value === null || value === undefined) return "-";
  return new Intl.NumberFormat(language, {
    style: "percent",
    maximumFractionDigits: 1,
    signDisplay: signed ? "exceptZero" : "auto",
  }).format(Number(value));
}

/** Money and prices: at most 2 decimals for amounts, more for small prices. */
export function formatAmount(value: string | number | null | undefined, language: string, signed = false): string {
  if (value === null || value === undefined) return "-";
  const number = Number(value);
  const digits = Math.abs(number) !== 0 && Math.abs(number) < 1 ? 4 : 2;
  return new Intl.NumberFormat(language, { maximumFractionDigits: digits, signDisplay: signed ? "exceptZero" : "auto" }).format(number);
}

/** Message for a failed command: the backend error code when the page knows it, otherwise a generic one. */
export function errorText(error: unknown, t: TFunction): string | null {
  if (!error) return null;
  const code = error instanceof ApiError ? error.code : "unexpected_error";
  return (KNOWN_ERRORS as readonly string[]).includes(code)
    ? t(`backtest.errors.${code as KnownError}`)
    : t("backtest.errors.unexpected_error");
}

const KNOWN_ERRORS = [
  "period_not_past",
  "leverage_out_of_range",
  "unknown_strategy",
  "market_type_mismatch",
  "run_active",
  "run_not_active",
  "job_finished",
  "unexpected_error",
] as const;
type KnownError = (typeof KNOWN_ERRORS)[number];
