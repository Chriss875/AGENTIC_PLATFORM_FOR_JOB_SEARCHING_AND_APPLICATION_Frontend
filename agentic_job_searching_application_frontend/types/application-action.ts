export type ApplicationAction = {
  id: string;
  applicationId: string;
  companyId: string;
  companyName: string;
  companyLogo: string | null;
  position: string;
  question: string;
  questionType: "written" | "single-choice";
  options: string[];
  order: number;
};