"use client";
import { Bookmark, BriefcaseBusiness } from "lucide-react";
import PostedTime from "./posted-time";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { Job } from "@/types/job";

type Props = {
  job: Job;
  isSelected: boolean;
  onSelectJob: (id: string) => void;
  isSaved: boolean;
  onToggleSave: (id: string) => void;
};

export default function JobCard({ job, isSelected, onSelectJob, isSaved, onToggleSave }: Props) {
  const isDarkMode = useDashboardTheme();
  return (
    <li
      className={`flex items-start border-t ${isDarkMode ? "border-zinc-800" : "border-zinc-200"} ${
        isSelected
          ? isDarkMode ? "bg-zinc-800" : "bg-zinc-100"
          : isDarkMode ? "hover:bg-zinc-900" : "hover:bg-zinc-50"
      }`}
    >
      <button
        type="button"
        aria-pressed={isSelected}
        onClick={() => onSelectJob(job.id)}
        className="flex min-h-24 min-w-0 flex-1 items-start gap-3 p-5 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-blue-600"
      >
        <BriefcaseBusiness
          size={24}
          className="mt-1 shrink-0"
          aria-hidden="true"
        />

        <span className="min-w-0">
          <span className="block font-medium">
            {job.title}
          </span>
          <span className="mt-1 block text-sm text-zinc-500">{job.company}</span>
          <span className="mt-1 block text-sm text-zinc-500">{[job.location, job.country].filter(Boolean).join(", ")}</span>
          <PostedTime postedAt={job.postedAt} />
        </span>
      </button>
      <button
        type="button"
        aria-label={`${isSaved ? "Unsave" : "Save"} ${job.title} at ${job.company}`}
        aria-pressed={isSaved}
        title={isSaved ? "Unsave job" : "Save job"}
        onClick={() => onToggleSave(job.id)}
        className={`mr-3 mt-4 flex size-10 shrink-0 items-center justify-center rounded-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${
          isDarkMode
            ? "text-white hover:bg-zinc-700"
            : "text-black hover:bg-zinc-200"
        }`}
      >
        <Bookmark size={20} fill={isSaved ? "currentColor" : "none"} aria-hidden="true" />
      </button>
    </li>
  );
}
