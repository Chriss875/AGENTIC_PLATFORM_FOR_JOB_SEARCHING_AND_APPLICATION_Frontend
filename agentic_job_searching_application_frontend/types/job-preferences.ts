export type RolePreferences = {
  areas: string[];
  roleTitles: string[];
  levels: string[];
  employmentTypes: string[];
};

export type PreferenceProject = {
  id: string;
  name: string;
  description: string;
  websiteUrl: string;
  githubUrl: string;
};

export type JobPreferences = RolePreferences & {
  industries: string[];
  targetCompanies: string[];
  sectorNotes: string;
  locations: string[];
  workModes: string[];
  projects: PreferenceProject[];
  // Employer
  employerTypes: string[];
  avoidCompanies: string[];
  agencyPolicy: string;
  // Location
  relocation: string;
  fieldWork: boolean;
  // Pay
  salaryCurrency: "TZS" | "USD";
  salaryMin: number;
  includeNoSalary: boolean;
  // Agent
  applyMode: string;
  minMatch: number;
  weeklyCap: number;
  alertTiming: string;
  language: string;
  quietStart: string;
  quietEnd: string;
  closingSoon: boolean;
  dealbreakers: string[];
};

export type UpdatePreference = <K extends keyof JobPreferences>(
  field: K, value: JobPreferences[K],
) => void;
