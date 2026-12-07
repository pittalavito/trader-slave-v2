import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "./translations/en.json";
import it from "./translations/it.json";

export const LANGUAGES = ["it", "en"] as const;

export type Language = (typeof LANGUAGES)[number];

const STORAGE_KEY = "language";

function savedLanguage(): Language {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === "en" ? "en" : "it";
  } catch {
    return "it";
  }
}

export function setLanguage(language: Language): void {
  void i18n.changeLanguage(language);
  document.documentElement.lang = language;
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {
    // Private mode or blocked storage: the choice lasts until the page is closed.
  }
}

void i18n.use(initReactI18next).init({
  resources: { it: { translation: it }, en: { translation: en } },
  lng: savedLanguage(),
  fallbackLng: "it",
  interpolation: { escapeValue: false },
});

export default i18n;
