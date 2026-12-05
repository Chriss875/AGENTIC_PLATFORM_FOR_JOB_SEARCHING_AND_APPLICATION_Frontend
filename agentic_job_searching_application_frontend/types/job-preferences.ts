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
};
