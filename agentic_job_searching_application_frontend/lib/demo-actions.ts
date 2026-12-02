import type { ApplicationAction } from "@/types/application-action";

export const demoActions: ApplicationAction[] = [
  {
    id: "action-1",
    applicationId: "application-1",
    companyId: "company-nmb",
    companyName: "NMB Bank",
    companyLogo: "/companies/NMB logo.png",
    position: "Principal Software Engineer",
    question:
      "Describe your experience building reliable banking applications.",
    questionType: "written",
    options: [],
    order: 1,
  },
  {
    id: "action-2",
    applicationId: "application-2",
    companyId: "company-example",
    companyName: "Example Technology",
    companyLogo: null,
    position: "Backend Software Engineer",
    question:
      "How would you describe your experience designing HTTP APIs?",
    questionType: "single-choice",
    options: ["Limited", "Moderate", "Strong", "Deep"],
    order: 1,
  },
  {
    id: "action-3",
    applicationId: "application-1",
    companyId: "company-nmb",
    companyName: "NMB Bank",
    companyLogo: "/companies/NMB logo.png",
    position: "Principal Software Engineer",
    question:
      "What practices do you use when reviewing another engineer's code?",
    questionType: "written",
    options: [],
    order: 2,
  },
];