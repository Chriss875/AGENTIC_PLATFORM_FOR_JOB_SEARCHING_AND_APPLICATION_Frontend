"use client";

import { useState } from "react";
import { Share } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { Job } from "@/types/job";

export default function JobActions({ job: selectedJob }: { job: Job }) {
  const isDarkMode = useDashboardTheme();
  const applicationButtonClass = `inline-flex min-h-9 cursor-pointer items-center justify-center rounded-full border px-3 text-xs font-medium transition-colors duration-150 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
    isDarkMode
      ? "border-zinc-500 bg-black text-white"
      : "border-transparent bg-black text-white"
  }`;
  const [applicationFeedback, setApplicationFeedback] = useState<{
    jobId: string;
    message: string;
  } | null>(null);
  return (<div>
    <div className="flex flex-wrap items-center gap-2">
      <button
        type="button"
        aria-label="Share this job"
        className={`flex size-9 cursor-pointer items-center justify-center bg-transparent focus-visible:outline-2 focus-visible:outline-blue-600 ${isDarkMode ? "text-white" : "text-black"
          }`}
      >
        <Share size={20} aria-hidden="true" />
      </button>

      <button
        type="button"
        className={applicationButtonClass}
        onClick={() => {
          if (selectedJob.applicationUrl) {
            window.open(selectedJob.applicationUrl, "_blank", "noopener,noreferrer");
            return;
          }
          setApplicationFeedback({
            jobId: selectedJob.id,
            message: "Demo: no employer application link is available yet.",
          });
        }}
      >
        Apply manually
      </button>

      <button
        type="button"
        className={applicationButtonClass}
        onClick={() => setApplicationFeedback({
          jobId: selectedJob.id,
          message: "Demo: AI-assisted applications are not connected yet.",
        })}
      >
        Apply with AI
      </button>
    </div>
    <p role="status" className="mt-2 text-xs text-zinc-500">
      {applicationFeedback?.jobId === selectedJob.id ? applicationFeedback.message : ""}
    </p>
  </div>);
}
