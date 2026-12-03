"use client";

import { useState } from "react";
import JobResults from "./job-results";
import JobDetails from "./job-details";
import type { Job } from "@/types/job";

export default function JobsWorkspace({ initialJobs }: { initialJobs: Job[] }) {
  const [selectedJobId, setSelectedJobId] = useState<string | null>(initialJobs[0]?.id ?? null);
  const [savedJobIds, setSavedJobIds] = useState<string[]>([]);

  function toggleSavedJob(jobId: string) {
    setSavedJobIds((previous) =>
      previous.includes(jobId)
        ? previous.filter((id) => id !== jobId)
        : [...previous, jobId]
    );
  }
  const selectedJob = initialJobs.find(job => job.id === selectedJobId);
  return (
    <div className="grid min-h-full xl:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]">
      <JobResults jobs={initialJobs} selectedJobId={selectedJobId} onSelectJob={setSelectedJobId} savedJobIds={savedJobIds} onToggleSave={toggleSavedJob} />
      <JobDetails jobs={initialJobs} selectedJob={selectedJob} onSelectJob={setSelectedJobId} />
    </div>
  );
}
