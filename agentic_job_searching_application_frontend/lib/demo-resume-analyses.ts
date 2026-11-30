import type { ResumeAnalysis } from "@/types/resume-analysis";

export const demoResumeAnalyses: Record<string, ResumeAnalysis> = {
  "job-1": {
    jobId: "job-1",
    resumeId: "demo-resume-1",
    keywords: [
      { id: "typescript", label: "TypeScript", matched: true },
      { id: "sql", label: "SQL", matched: true },
      { id: "api-design", label: "API design", matched: true },
      { id: "security", label: "Security", matched: false },
      { id: "testing", label: "Testing", matched: true },
      { id: "leadership", label: "Leadership", matched: false },
      { id: "databases", label: "Databases", matched: true },
      { id: "architecture", label: "Architecture", matched: false },
      { id: "reliability", label: "Reliability", matched: false },
      { id: "collaboration", label: "Collaboration", matched: true },
      { id: "code-review", label: "Code review", matched: false },
    ],
  },
};