import { Button, Checkbox, Group, NumberInput, Paper, Select, SimpleGrid, Stack, Text, Title } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { TIMEFRAMES, type Timeframe } from "../../market/models/chartModels";
import type { MarketSummaryResponse } from "../../market/models/marketModels";
import { defaultParams, type StrategyDraft } from "../helpers/strategyDraft";
import type { StrategySpecResponse } from "../models/backtestModels";
import { StrategyParamsFields } from "./StrategyParamsFields";

/** What every strategy card shares: the choices of the form and the run around it. */
export type StrategyChoices = {
  strategies: StrategySpecResponse[];
  markets: MarketSummaryResponse[];
  capital: number;
  isSpot: boolean;
};

/** What a card can do to its strategy; no onRemove when it is the only one. */
export type StrategyActions = {
  onChange: (change: Partial<StrategyDraft>) => void;
  onRemove?: () => void;
};

type Props = { index: number; draft: StrategyDraft; choices: StrategyChoices; actions: StrategyActions };

const LEVERAGES = ["1", "2", "3"]; // under the app cap of 3x

/** One strategy of the launch form: which one, its capital, risk and markets, then its own parameters. */
export function StrategyCard({ index, draft, choices, actions }: Props) {
  const { t } = useTranslation();
  const { strategies, markets, capital, isSpot } = choices;
  const { onChange, onRemove } = actions;
  const spec = strategies.find((item) => item.name === draft.strategy);

  return (
    <Paper withBorder p="md" radius="md">
      <Stack>
        <Group justify="space-between">
          <Title order={3}>{t("backtest.form.strategyTitle", { number: index + 1 })}</Title>
          {onRemove && (
            <Button size="xs" variant="subtle" color="red" onClick={onRemove}>
              {t("backtest.form.remove")}
            </Button>
          )}
        </Group>
        <SimpleGrid cols={{ base: 1, md: 3 }}>
          <Select
            label={t("backtest.form.strategy")}
            placeholder={strategies.length === 0 ? t("backtest.form.noStrategies") : undefined}
            data={strategies.map((item) => item.name)}
            value={draft.strategy}
            onChange={(value) => onChange({ strategy: value, params: defaultParams(strategies.find((item) => item.name === value)) })}
          />
          <Select
            label={t("backtest.form.timeframe")}
            data={TIMEFRAMES}
            value={draft.timeframe}
            onChange={(value) => onChange({ timeframe: (value ?? "5m") as Timeframe })}
            allowDeselect={false}
          />
          <NumberInput
            label={t("backtest.form.share")}
            description={t("backtest.form.shareHint", { value: Math.round((capital * draft.share) / 100) })}
            suffix="%"
            min={1}
            max={100}
            value={draft.share}
            onChange={(value) => onChange({ share: Number(value) || 0 })}
          />
          <NumberInput
            label={t("backtest.form.risk")}
            description={t("backtest.form.riskHint")}
            suffix="%"
            min={0.1}
            max={10}
            step={0.1}
            decimalScale={2}
            value={draft.risk}
            onChange={(value) => onChange({ risk: Number(value) || 0 })}
          />
          <Select
            label={t("backtest.form.leverage")}
            description={t("backtest.form.leverageHint")}
            data={LEVERAGES.map((value) => ({ value, label: `${value}x` }))}
            value={isSpot ? "1" : draft.leverage}
            disabled={isSpot}
            onChange={(value) => onChange({ leverage: value ?? "1" })}
            allowDeselect={false}
          />
          <NumberInput
            label={t("backtest.form.brake")}
            description={t("backtest.form.brakeHint")}
            suffix="%"
            min={0.1}
            max={100}
            value={draft.brake}
            onChange={(value) => onChange({ brake: value === "" ? "" : Number(value) })}
          />
        </SimpleGrid>
        <Checkbox.Group
          label={t("backtest.form.markets")}
          value={draft.marketIds.map(String)}
          onChange={(values) => onChange({ marketIds: values.map(Number) })}
        >
          <Group mt="xs">
            {markets.length === 0 && <Text c="dimmed">{t("backtest.form.noMarkets")}</Text>}
            {markets.map((market) => (
              <Checkbox
                key={market.market_id}
                value={String(market.market_id)}
                label={`${market.symbol} ${t(`market.types.${market.market_type}`)}`}
              />
            ))}
          </Group>
        </Checkbox.Group>
        {spec && spec.params.length > 0 && (
          <StrategyParamsFields spec={spec} values={draft.params} onChange={(params) => onChange({ params })} />
        )}
      </Stack>
    </Paper>
  );
}
