import { NumberInput, SimpleGrid, Stack, Text, Title } from "@mantine/core";
import { useTranslation } from "react-i18next";
import { isParamValid, type ParamValues, shownValue } from "../helpers/strategyDraft";
import type { StrategySpecResponse } from "../models/backtestModels";

type Props = {
  spec: StrategySpecResponse;
  values: ParamValues;
  onChange: (values: ParamValues) => void;
};

/** The parameters of the chosen strategy, prefilled with the defaults: fractions in %, integers as numbers. */
export function StrategyParamsFields({ spec, values, onChange }: Props) {
  const { t } = useTranslation();

  return (
    <Stack gap="xs">
      <Title order={4}>{t("backtest.form.params")}</Title>
      <Text size="sm" c="dimmed">
        {t("backtest.form.paramsHint")}
      </Text>
      <SimpleGrid cols={{ base: 1, md: 3 }}>
        {spec.params.map((param) => {
          const isFraction = param.value_type === "fraction";
          const value = values[param.key];
          const range = { min: shownValue(param, param.minimum), max: shownValue(param, param.maximum) };
          return (
            <NumberInput
              key={param.key}
              label={t(`backtest.params.${param.key}`, { defaultValue: param.key })}
              description={t(`backtest.paramHints.${param.key}`, { defaultValue: "" })}
              suffix={isFraction ? "%" : undefined}
              decimalScale={isFraction ? 3 : 0}
              step={isFraction ? 0.05 : 1}
              min={range.min}
              max={range.max}
              value={value ?? ""}
              error={isParamValid(param, value) ? undefined : t("backtest.form.paramRange", range)}
              onChange={(next) => onChange({ ...values, [param.key]: next === "" ? "" : Number(next) })}
            />
          );
        })}
      </SimpleGrid>
    </Stack>
  );
}
