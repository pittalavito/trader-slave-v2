import { Grid, Stack } from "@mantine/core";
import { ActiveImport } from "./ActiveImport";
import { isActive } from "./flow";
import { ImportForm } from "./ImportForm";
import type { ImportJob, MarketSummary } from "./queries";
import { RecentImports } from "./RecentImports";

/** New import on the left; running, waiting and recent imports on the right. */
export function ImportsTab({ markets, jobs }: { markets: MarketSummary[]; jobs: ImportJob[] }) {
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
