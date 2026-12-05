import TrackedJobsBoard from "@/components/tracked-jobs/tracked-jobs-board";
import { demoTrackedJobs } from "@/lib/demo-tracked-jobs";

export default function TrackedJobsPage() {
  return <TrackedJobsBoard initialJobs={demoTrackedJobs} />;
}
