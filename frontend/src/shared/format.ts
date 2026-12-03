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
