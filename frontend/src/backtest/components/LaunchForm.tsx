import { Alert, Button, Group, NumberInput, Paper, Select, SimpleGrid, Stack, TextInput, Title } from "@mantine/core";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { CostProfileResponse } from "../../costProfiles/models/costProfileModels";
import type { MarketSummaryResponse } from "../../market/models/marketModels";
import { ConfirmButton } from "../../shared/ConfirmButton";
import { errorText } from "../../shared/errors";
import { useLaunchBacktest } from "../api/backtestQueries";
import type { LaunchDraft } from "../helpers/launchDraft";
import { fraction, isStrategyValid, newStrategy, type StrategyDraft, toStrategy } from "../helpers/strategyDraft";
import type { BacktestRequest, StrategySpecResponse } from "../models/backtestModels";
import { StrategyCard, type StrategyChoices } from "./StrategyCard";

/** What the form offers to pick from. */
export type LaunchLists = {
  profiles: CostProfileResponse[];
  strategies: StrategySpecResponse[];
  markets: MarketSummaryResponse[];
};

type Props = { lists: LaunchLists; initial: LaunchDraft; onLaunched: (runId: number) => void };

const SLIPPAGE_MULTIPLIERS = ["1", "2", "3"] as const;

/** The form of a new backtest: period, capital and costs of the run, then its strategies and the portfolio brakes. */
export function LaunchForm({ lists, initial, onLaunched }: Props) {
  const { t } = useTranslation();
  const { profiles, strategies, markets } = lists;
  const launch = useLaunchBacktest();
  const [name, setName] = useState(initial.name);
  const [start, setStart] = useState(initial.start);
  const [end, setEnd] = useState(initial.end);
  const [capital, setCapital] = useState<number | string>(initial.capital);
  const [profileId, setProfileId] = useState<string | null>(initial.profileId);
  const [slippage, setSlippage] = useState(initial.slippage);
  const [items, setItems] = useState<StrategyDraft[]>(initial.items);
  const [portfolioBrake, setPortfolioBrake] = useState<number | "">(initial.portfolioBrake);
  const [maxPositions, setMaxPositions] = useState<number | "">(initial.maxPositions);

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
