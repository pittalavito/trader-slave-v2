/** Numbers and dates in the language of the page; dates and times in the time zone of who is looking. */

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

/** "+8,4%" from a fraction (0.084); "-" when there is no value. Fees need more digits: 0.0005 with 3 digits is "0,05%". */
export function formatPercent(value: string | number | null | undefined, language: string, signed = true, digits = 1): string {
  if (value === null || value === undefined) return "-";
  return new Intl.NumberFormat(language, {
    style: "percent",
    maximumFractionDigits: digits,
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
