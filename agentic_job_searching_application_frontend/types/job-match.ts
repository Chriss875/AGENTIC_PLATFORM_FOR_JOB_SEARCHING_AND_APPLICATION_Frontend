// Flask can return an analysis for the selected job and the user's resume/profile.
// A match score expresses fit with the job, not the probability of being hired.
export type JobMatchAnalysis =
  | { status: "ready"; score: number; source: "demo" | "analysis"; explanation: string }
  | { status: "pending" | "unavailable"; explanation?: string };
