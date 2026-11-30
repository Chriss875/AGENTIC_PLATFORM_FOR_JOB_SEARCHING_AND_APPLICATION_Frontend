export type ResumeKeyword = {
  id: string;
  label: string;
  matched: boolean;
};

export type ResumeAnalysis = {
  jobId: string;
  resumeId: string;
  keywords: ResumeKeyword[];
};