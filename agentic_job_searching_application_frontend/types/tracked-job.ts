import type { Job } from "./job";

export const applicationStages = [
  { id: "saved", label: "Saved", dotClass: "text-zinc-400" },
  { id: "needs-action", label: "Needs Action", dotClass: "text-amber-600" },
  { id: "applying", label: "Applying", dotClass: "text-green-500" },
  { id: "submitted", label: "Submitted", dotClass: "text-blue-500" },
  { id: "interview", label: "Interview", dotClass: "text-violet-500" },
  { id: "offer", label: "Offer", dotClass: "text-emerald-500" },
] as const;

export type ApplicationStage = (typeof applicationStages)[number]["id"];

export type TrackedJob = {
  id: string;
  job: Job;
  stage: ApplicationStage;
};
