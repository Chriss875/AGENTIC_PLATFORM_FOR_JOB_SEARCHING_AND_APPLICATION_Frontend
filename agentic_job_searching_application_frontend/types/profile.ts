export type ProfileExperience = {
  id: string;
  role: string;
  company: string;
  employmentType: string;
  startDate: string;
  endDate: string;
  description: string;
};

export type ProfileEducation = {
  id: string;
  school: string;
  qualification: string;
  startDate: string;
  endDate: string;
  description: string;
};

export const extraProfileSections = ["Languages", "Projects", "Volunteering", "Awards", "Publications", "Patents"] as const;
export type ExtraProfileSection = typeof extraProfileSections[number];
export type ProfileExtra = { id: string; title: string; description: string; url: string };

export type UserProfile = {
  fullName: string;
  firstName: string;
  lastName: string;
  birthday: string;
  address: string;
  address2: string;
  postalCode: string;
  headline: string;
  email: string;
  phone: string;
  city: string;
  country: string;
  jobSearchStatus: string;
  bio: string;
  lookingFor: string;
  linkedInUrl: string;
  websiteUrl: string;
  githubUrl: string;
  skills: string[];
  experience: ProfileExperience[];
  education: ProfileEducation[];
  extras: Record<ExtraProfileSection, ProfileExtra[]>;
};
