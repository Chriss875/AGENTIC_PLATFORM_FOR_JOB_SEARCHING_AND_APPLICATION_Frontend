export type ProfileExperience = {
  id: string;
  role: string;
  company: string;
  /** Job function, from the same list as the Areas preference. */
  area: string;
  employmentType: string;
  region: string;
  /** Months as YYYY-MM. */
  startDate: string;
  endDate: string;
  current: boolean;
  description: string;
};

export type ProfileEducation = {
  id: string;
  /** Level code such as "nta6" or "bachelor". */
  level: string;
  field: string;
  institution: string;
  result: string;
  status: "completed" | "studying";
  startYear: string;
  endYear: string;
  description: string;
};

export type ProfileRegistration = { id: string; body: string; status: string; number: string; expiry: string };
export type ProfileLanguage = { id: string; language: string; level: string };
export type ProfileProject = { id: string; name: string; description: string; websiteUrl: string; githubUrl: string };

export const extraProfileSections = ["Volunteering", "Awards", "Publications", "Patents"] as const;
export type ExtraProfileSection = typeof extraProfileSections[number];
export type ProfileExtra = { id: string; title: string; description: string; url: string };

export type UserProfile = {
  firstName: string;
  lastName: string;
  headline: string;
  email: string;
  /** Stored as +255712345678; the agent sends jobs here. */
  whatsapp: string;
  phone: string;
  region: string;
  town: string;
  birthday: string;
  address: string;
  address2: string;
  postalCode: string;
  jobSearchStatus: string;
  bio: string;
  lookingFor: string;
  linkedInUrl: string;
  websiteUrl: string;
  githubUrl: string;
  skills: string[];
  licenceClasses: string[];
  experience: ProfileExperience[];
  education: ProfileEducation[];
  registrations: ProfileRegistration[];
  languages: ProfileLanguage[];
  projects: ProfileProject[];
  extras: Record<ExtraProfileSection, ProfileExtra[]>;
};

/** Facts the backend works out from the profile. */
export type ProfileSummary = {
  fullName: string;
  highestEducation: string;
  highestEducationLevel: string;
  experienceMonths: number;
  experienceYears: number;
};

export type Choice = { value: string; label: string };

export type ProfileOptions = {
  educationLevels: (Choice & { group: string })[];
  resultsByGroup: Record<string, string[]>;
  educationStatus: Choice[];
  fieldsOfStudy: string[];
  institutions: string[];
  registrationBodies: string[];
  registrationStatus: Choice[];
  skills: string[];
  languages: string[];
  languageLevels: Choice[];
  licenceClasses: Choice[];
  employmentTypes: string[];
  jobSearchStatus: string[];
  regions: string[];
  /** Shared with Job Preferences. */
  areas: string[];
  roleTitles: string[];
  companies: string[];
};
