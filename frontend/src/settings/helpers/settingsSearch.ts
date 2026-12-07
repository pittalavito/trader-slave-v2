export const SETTINGS_TABS = ["costProfiles"] as const;
export type SettingsTab = (typeof SETTINGS_TABS)[number];

/** What the Settings page keeps in its address: the open tab. */
export type SettingsSearch = { tab?: SettingsTab };

/** Reads the address safely: an unknown tab is dropped instead of breaking the page. */
export function parseSettingsSearch(search: Record<string, unknown>): SettingsSearch {
  return { tab: SETTINGS_TABS.includes(search.tab as SettingsTab) ? (search.tab as SettingsTab) : undefined };
}
