import { Grid, Stack } from "@mantine/core";
import { isActive } from "../helpers/importFlow";
import type { ImportJobResponse, MarketSummaryResponse } from "../models/marketModels";
import { ActiveImport } from "./ActiveImport";
import { ImportForm } from "./ImportForm";
import { RecentImports } from "./RecentImports";

/** New import on the left; running, waiting and recent imports on the right. */
export function ImportsTab({ markets, jobs }: { markets: MarketSummaryResponse[]; jobs: ImportJobResponse[] }) {
  const active = jobs.filter(isActive).reverse(); // oldest first: the running one, then the queue
  return (
    <Grid>
      <Grid.Col span={{ base: 12, md: 5, lg: 4 }}>
        <ImportForm markets={markets} jobs={jobs} />
      </Grid.Col>
      <Grid.Col span={{ base: 12, md: 7, lg: 8 }}>
        <Stack>
          {active.map((job) => (
            <ActiveImport key={job.id} job={job} />
          ))}
          <RecentImports jobs={jobs} />
        </Stack>
      </Grid.Col>
    </Grid>
  );
}
