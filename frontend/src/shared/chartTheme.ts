import { ColorType, type DeepPartial, TickMarkType, type Time, type TimeChartOptions } from "lightweight-charts";

export type ChartColors = {
  background: string;
  text: string;
  grid: string;
  up: string;
  down: string;
  muted: string;
  warn: string;
  accent: string;
  volume: string;
  gap: string;
};

const LIGHT: ChartColors = {
  background: "#ffffff",
  text: "#63635e",
  grid: "#f0efea",
  up: "#1f7a4d",
  down: "#b3261e",
  muted: "#b9b8b2",
  warn: "#c97a00",
  accent: "#2457c5",
  volume: "rgba(99, 99, 94, 0.25)",
  gap: "rgba(179, 38, 30, 0.14)",
};

const DARK: ChartColors = {
  background: "#242424",
  text: "#a3a29b",
  grid: "#2e2e2e",
  up: "#6fd39d",
  down: "#ff8a80",
  muted: "#6b6a64",
  warn: "#f2b55c",
  accent: "#7ea2ff",
  volume: "rgba(163, 162, 155, 0.25)",
  gap: "rgba(255, 138, 128, 0.16)",
};

export function colorsFor(scheme: "light" | "dark"): ChartColors {
  return scheme === "dark" ? DARK : LIGHT;
}

/** Options of the chart; times in the viewer's time zone (the data is in UTC seconds). */
export function chartOptions(colors: ChartColors, language: string): DeepPartial<TimeChartOptions> {
  return {
    autoSize: true,
    layout: {
      background: { type: ColorType.Solid, color: colors.background },
      textColor: colors.text,
      fontFamily: "system-ui, sans-serif",
    },
    grid: { vertLines: { color: colors.grid }, horzLines: { color: colors.grid } },
    rightPriceScale: { minimumWidth: 80 },
    timeScale: { timeVisible: true, secondsVisible: false, tickMarkFormatter: (t: Time, type: number) => formatTick(t, type, language) },
    localization: { locale: language, timeFormatter: (t: Time) => formatTime(t, language) },
    crosshair: { mode: 0 },
  };
}

/** Crosshair label: date and time in the viewer's time zone. */
function formatTime(time: Time, language: string): string {
  return new Intl.DateTimeFormat(language, { dateStyle: "medium", timeStyle: "short" }).format(new Date((time as number) * 1000));
}

/** Axis labels in the viewer's time zone: year, month, day or hour depending on the zoom. */
function formatTick(time: Time, type: number, language: string): string {
  const date = new Date((time as number) * 1000);
  const options: Record<number, Intl.DateTimeFormatOptions> = {
    [TickMarkType.Year]: { year: "numeric" },
    [TickMarkType.Month]: { month: "short" },
    [TickMarkType.DayOfMonth]: { day: "numeric", month: "short" },
  };
  return new Intl.DateTimeFormat(language, options[type] ?? { hour: "2-digit", minute: "2-digit" }).format(date);
}
