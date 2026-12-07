import type { TFunction } from "i18next";
import { ApiError } from "../api/client";
import it from "../translations/it.json";

/** Areas whose translations have an `errors` group with one text per backend error code. */
export type ErrorArea = "backtest" | "market" | "costProfiles";

/** Message for a failed command: the backend error code when the area knows it, otherwise a generic one. */
export function errorText(error: unknown, t: TFunction, area: ErrorArea): string | null {
  if (!error) return null;
  const code = error instanceof ApiError ? error.code : "unexpected_error";
  if (area === "backtest") return t(`backtest.errors.${knownCode(code, it.backtest.errors)}`);
  if (area === "market") return t(`market.errors.${knownCode(code, it.market.errors)}`);
  return t(`costProfiles.errors.${knownCode(code, it.costProfiles.errors)}`);
}

function knownCode<T extends { unexpected_error: string }>(code: string, texts: T): keyof T {
  return code in texts ? (code as keyof T) : "unexpected_error";
}
