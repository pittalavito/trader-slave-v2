import { Stack, Text, Title } from "@mantine/core";
import { useSuspenseQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { meQuery } from "../auth/session";

export function HomePage() {
  const { t } = useTranslation();
  const { data: user } = useSuspenseQuery(meQuery);
  if (!user) return null;
  return (
    <Stack>
      <Title order={2}>{t("home.welcome", { email: user.email })}</Title>
      <Text>{t("home.role", { role: t(`roles.${user.role}`) })}</Text>
      <Text c="dimmed">{t("home.empty")}</Text>
    </Stack>
  );
}
