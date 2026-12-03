export type ActionCategory = "needs-input" | "manual";

export type ApplicationAction = {
  id: string;
  applicationId: string;
  companyId: string;
  companyName: string;
  companyLogo: string | null;
  position: string;
  category: ActionCategory;
  applicationUrl: string | null;
  question: string;
  questionType: "written" | "single-choice";
  options: string[];
  order: number;
};
