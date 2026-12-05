import { demoJobs } from "./demo-jobs";
import type { TrackedJob } from "@/types/tracked-job";

// Fictional application progress for practicing the frontend.
export const demoTrackedJobs: TrackedJob[] = demoJobs.map((job) => ({
  id: `tracked-${job.id}`,
  job,
  stage: "offer",
}));
