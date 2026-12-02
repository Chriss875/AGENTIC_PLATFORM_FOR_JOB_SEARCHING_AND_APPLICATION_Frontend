import JobsWorkspace from "@/components/jobs/jobs-workspace";
import { demoJobs } from "@/lib/demo-jobs";

export default function NewJobsPage() {
  return <JobsWorkspace initialJobs={demoJobs} />;
}
