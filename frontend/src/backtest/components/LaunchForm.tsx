import { Alert, Button, Group, NumberInput, Paper, Select, SimpleGrid, Stack, TextInput, Title } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { CostProfileResponse } from "../../costProfiles/models/costProfileModels";
import type { MarketSummaryResponse } from "../../market/models/marketModels";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { useLaunchBacktest } from "../api/backtestQueries";
import { fraction, isStrategyValid, newStrategy, type StrategyDraft, toStrategy } from "../helpers/strategyDraft";
import type { BacktestRequest, StrategySpecResponse } from "../models/backtestModels";
import { StrategyCard, type StrategyChoices } from "./StrategyCard";

type Props = {
  profiles: CostProfileResponse[];
  strategies: StrategySpecResponse[];
  markets: MarketSummaryResponse[];
  onLaunched: (runId: number) => void;
};

const SLIPPAGE_MULTIPLIERS = ["1", "2", "3"] as const;

/** Yesterday as YYYY-MM-DD: a backtest must end before today. */
function yesterday(): string {
  return new Date(Date.now() - 86_400_000).toISOString().slice(0, 10);
}

/** The form of a new backtest: period, capital and costs of the run, then its strategies and the portfolio brakes. */
export function LaunchForm({ profiles, strategies, markets, onLaunched }: Props) {
  const { t } = useTranslation();
  const launch = useLaunchBacktest();
  const [name, setName] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState(yesterday());
  const [capital, setCapital] = useState<number | string>(10000);
  const [profileId, setProfileId] = useState<string | null>(profiles[0] ? String(profiles[0].id) : null);
  const [slippage, setSlippage] = useState("1");
  const [items, setItems] = useState<StrategyDraft[]>([newStrategy(100)]);
  const [portfolioBrake, setPortfolioBrake] = useState<number | "">(5);
  const [maxPositions, setMaxPositions] = useState<number | "">(5);

  const profile = profiles.find((item) => String(item.id) === profileId);
  const isSpot = profile?.market_type === "spot";
  const usable = markets.filter((market) => market.market_type === profile?.market_type && market.candles > 0);
  const totalShare = items.reduce((sum, item) => sum + item.share, 0);
  const isComplete =
    name.trim() !== "" && start !== "" && end >= start && Number(capital) > 0 && profile !== undefined && totalShare <= 100;
  const specOf = (item: StrategyDraft) => strategies.find((spec) => spec.name === item.strategy);
  const isValid = isComplete && items.every((item) => isStrategyValid(item, specOf(item)));
  const update = (index: number, change: Partial<StrategyDraft>) =>
    setItems((previous) => previous.map((item, i) => (i === index ? { ...item, ...change } : item)));

  const form = (): BacktestRequest => ({
    name: name.trim(),
    period_start: start,
    period_end: end,
    starting_capital: String(capital),
    currency: "USDT",
    cost_profile_id: Number(profileId),
    slippage_multiplier: slippage,
    daily_loss_limit: portfolioBrake === "" ? null : fraction(portfolioBrake),
    max_open_positions: maxPositions === "" ? null : maxPositions,
    strategies: items.map((item) => toStrategy(item, specOf(item), isSpot)),
  });
  const error = errorText(launch.error, t, "backtest");
  const choices: StrategyChoices = { strategies, markets: usable, capital: Number(capital), isSpot };

  return (
    <Stack>
      <Paper withBorder p="md" radius="md">
        <Stack>
          <Title order={3}>{t("backtest.form.run")}</Title>
          <SimpleGrid cols={{ base: 1, md: 3 }}>
            <TextInput label={t("backtest.form.name")} value={name} onChange={(e) => setName(e.currentTarget.value)} required />
            <TextInput
              type="date"
              label={t("backtest.form.start")}
              description={t("backtest.form.startHint")}
              value={start}
              onChange={(e) => setStart(e.currentTarget.value)}
              required
            />
            <TextInput type="date" label={t("backtest.form.end")} value={end} onChange={(e) => setEnd(e.currentTarget.value)} required />
            <NumberInput
              label={t("backtest.form.capital")}
              suffix=" USDT"
              min={1}
              thousandSeparator
              value={capital}
              onChange={setCapital}
            />
            <Select
              label={t("backtest.form.profile")}
              description={t("backtest.form.profileHint")}
              data={profiles.map((item) => ({ value: String(item.id), label: item.name }))}
              value={profileId}
              onChange={(value) => {
                setProfileId(value);
                setItems((previous) => previous.map((item) => ({ ...item, marketIds: [] })));
              }}
              allowDeselect={false}
            />
            <Select
              label={t("backtest.form.slippage")}
              description={t("backtest.form.slippageHint")}
              data={SLIPPAGE_MULTIPLIERS.map((value) => ({ value, label: t(`backtest.form.slippage${value}`) }))}
              value={slippage}
              onChange={(value) => setSlippage(value ?? "1")}
              allowDeselect={false}
            />
          </SimpleGrid>
        </Stack>
      </Paper>

      {items.map((item, index) => (
        <StrategyCard
          key={`strategy-${index.toString()}`}
          index={index}
          draft={item}
          choices={choices}
          actions={{
            onChange: (change) => update(index, change),
            onRemove: items.length > 1 ? () => setItems((previous) => previous.filter((_, i) => i !== index)) : undefined,
          }}
        />
      ))}
      <Group>
        <Button variant="default" onClick={() => setItems((previous) => [...previous, newStrategy(Math.max(0, 100 - totalShare))])}>
          {t("backtest.form.add")}
        </Button>
      </Group>

      <Paper withBorder p="md" radius="md">
        <Stack>
          <Title order={3}>{t("backtest.form.portfolio")}</Title>
          <SimpleGrid cols={{ base: 1, md: 3 }}>
            <NumberInput
              label={t("backtest.form.portfolioBrake")}
              description={t("backtest.form.portfolioBrakeHint")}
              suffix="%"
              min={0.1}
              max={100}
              value={portfolioBrake}
              onChange={(value) => setPortfolioBrake(value === "" ? "" : Number(value))}
            />
            <NumberInput
              label={t("backtest.form.maxPositions")}
              min={1}
              max={50}
              value={maxPositions}
              onChange={(value) => setMaxPositions(value === "" ? "" : Number(value))}
            />
          </SimpleGrid>
          {totalShare > 100 && <Alert color="yellow">{t("backtest.form.sharesOver")}</Alert>}
          {error && <Alert color="red">{error}</Alert>}
          <Group>
            <ConfirmButton
              loading={launch.isPending}
              disabled={!isValid}
              label={t("backtest.form.submit")}
              title={t("backtest.form.confirmTitle")}
              message={t("backtest.form.confirmMessage")}
              confirmLabel={t("backtest.form.submit")}
              onConfirm={() => launch.mutate(form(), { onSuccess: (report) => onLaunched(report.run.id) })}
            />
          </Group>
        </Stack>
      </Paper>
    </Stack>
  );
}
