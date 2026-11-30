// Translation keys are checked by TypeScript: a missing key does not compile.
import "i18next";
import type it from "./translations/it.json";

declare module "i18next" {
  interface CustomTypeOptions {
    resources: { translation: typeof it };
  }
}
