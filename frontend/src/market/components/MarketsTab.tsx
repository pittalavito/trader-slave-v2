import { Alert, Chip, Group, Paper, Select, Stack, Text, TextInput } from "@mantine/core";
import { Link } from "@tanstack/react-router";
import { useTranslation } from "react-i18next";
import { coinOf, describeRequest, filterMarkets, isActive, stageOf } from "../helpers/importFlow";
import type { MarketSearch } from "../helpers/marketSearch";
import { type ImportJobResponse, MARKET_TYPES, type MarketSummaryResponse, type Stage } from "../models/marketModels";
import { SummaryTable } from "./SummaryTable";

const STAGES: Stage[] = ["toReview", "checked", "locked", "loading"];

const ALL = "all";

const LINK_STYLE = {
  color: "var(--mantine-color-anchor)",
  textDecoration: "none",
  fontWeight: 600,
  fontSize: "var(--mantine-font-size-sm)",
};

type Props = {
  markets: MarketSummaryResponse[];
  jobs: ImportJobResponse[];
  search: MarketSearch;
  onSearch: (change: Partial<MarketSearch>) => void;
};

/** The stored markets with their path (load, check, lock, update), searchable and filterable. */
export function MarketsTab({ markets, jobs, search, onSearch }: Props) {
  const { t } = useTranslation();
  const steps = (["load", "check", "lock", "update"] as const).map((step, index) => `${index + 1} ${t(`market.steps.${step}`)}`);
  return (
    <Stack>
      <Text size="sm" c="dimmed">
        {steps.join("  ·  ")}
      </Text>
      <ActiveBanner jobs={jobs} />
      <Paper withBorder p="md" radius="md">
        <Stack>
          <Filters markets={markets} jobs={jobs} search={search} onSearch={onSearch} />
          <SummaryTable markets={filterMarkets(markets, search, jobs.filter(isActive))} jobs={jobs} />
        </Stack>
      </Paper>
    </Stack>
  );
}

function ActiveBanner({ jobs }: { jobs: ImportJobResponse[] }) {
  const { t, i18n } = useTranslation();
  const [running, ...waiting] = jobs.filter(isActive).reverse();
  if (!running) return null;
  return (
    <Alert color="blue">
      <Group justify="space-between" gap="xs">
        <Text size="sm">{t("market.banner", { what: describeRequest(running, t, i18n.language), count: waiting.length })}</Text>
        <Link to="/market-data" search={{ tab: "imports" }} style={LINK_STYLE}>
          {t("market.bannerLink")}
        </Link>
      </Group>
    </Alert>
  );
}

function Filters({ markets, jobs, search, onSearch }: Props) {
  const { t } = useTranslation();
  const activeJobs = jobs.filter(isActive);
  const coins = [...new Set(markets.map(coinOf))].sort();
  const count = (stage: Stage) => markets.filter((market) => stageOf(market, activeJobs) === stage).length;
  return (
    <Stack gap="xs">
      <Group gap="xs">
        <TextInput
          placeholder={t("market.filters.search")}
          aria-label={t("market.filters.search")}
          value={search.q ?? ""}
          onChange={(e) => onSearch({ q: e.currentTarget.value || undefined })}
          w={260}
        />
        <Select
          aria-label={t("market.filters.coin")}
          data={[{ value: ALL, label: t("market.filters.allCoins") }, ...coins]}
          value={search.coin ?? ALL}
          onChange={(value) => onSearch({ coin: value === ALL ? undefined : (value ?? undefined) })}
          allowDeselect={false}
          w={160}
        />
        <Select
          aria-label={t("market.filters.type")}
          data={[
            { value: ALL, label: t("market.filters.allTypes") },
            ...MARKET_TYPES.map((type) => ({ value: type, label: t(`market.types.${type}`) })),
          ]}
          value={search.type ?? ALL}
          onChange={(value) => onSearch({ type: value === ALL ? undefined : (value as MarketSearch["type"]) })}
          allowDeselect={false}
          w={180}
        />
      </Group>
      <Chip.Group value={search.stage ?? ALL} onChange={(value) => onSearch({ stage: value === ALL ? undefined : (value as Stage) })}>
        <Group gap="xs">
          <Chip value={ALL} size="sm">
            {t("market.filters.allStages", { count: markets.length })}
          </Chip>
          {STAGES.map((stage) => (
            <Chip key={stage} value={stage} size="sm">
              {t(`market.filters.stages.${stage}`, { count: count(stage) })}
            </Chip>
          ))}
        </Group>
      </Chip.Group>
    </Stack>
  );
}
