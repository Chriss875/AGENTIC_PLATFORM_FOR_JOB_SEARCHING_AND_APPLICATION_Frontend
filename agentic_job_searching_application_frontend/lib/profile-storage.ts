import type { ProfileOptions, ProfileSummary, UserProfile } from "@/types/profile";
import { apiRequest } from "./api-client";

const LEGACY_STORAGE_KEY = "user-profile:v1";
const PROFILE_UPDATED_EVENT = "user-profile-updated";

export type ProfileState = { profile: UserProfile; summary: ProfileSummary; updatedAt: string | null };

export function createEmptyProfile(): UserProfile {
  return {
    firstName: "", lastName: "", headline: "", email: "", whatsapp: "", phone: "",
    region: "", town: "", birthday: "", address: "", address2: "", postalCode: "",
    jobSearchStatus: "Not specified", bio: "", lookingFor: "",
    linkedInUrl: "", websiteUrl: "", githubUrl: "",
    skills: [], licenceClasses: [], experience: [], education: [], registrations: [],
    languages: [], projects: [],
    extras: { Volunteering: [], Awards: [], Publications: [], Patents: [] },
  };
}

export const emptySummary: ProfileSummary = {
  fullName: "", highestEducation: "", highestEducationLevel: "", experienceMonths: 0, experienceYears: 0,
};

export const emptyProfileOptions: ProfileOptions = {
  educationLevels: [], resultsByGroup: {}, educationStatus: [], fieldsOfStudy: [], institutions: [],
  registrationBodies: [], registrationStatus: [], skills: [], languages: [], languageLevels: [],
  licenceClasses: [], employmentTypes: [], jobSearchStatus: [], regions: [],
  areas: [], roleTitles: [], companies: [],
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isProfileState(value: unknown): value is ProfileState {
  return isRecord(value) && isRecord(value.profile) && isRecord(value.summary)
    && Array.isArray(value.profile.education) && Array.isArray(value.profile.experience)
    && typeof value.profile.firstName === "string";
}

export async function loadProfileOptions(): Promise<ProfileOptions> {
  const taxonomy = await apiRequest<{
    profile: Omit<ProfileOptions, "areas" | "roleTitles" | "companies">;
    areas: string[]; roleTitles: string[]; targetCompanies: string[];
  }>("/api/taxonomy");
  return { ...taxonomy.profile, areas: taxonomy.areas, roleTitles: taxonomy.roleTitles, companies: taxonomy.targetCompanies };
}

export async function loadProfile(): Promise<ProfileState> {
  const state = await apiRequest<unknown>("/api/profile");
  if (!isProfileState(state)) throw new Error("The saved profile could not be read.");
  return state;
}

export async function saveProfile(profile: UserProfile): Promise<ProfileState> {
  const state = await apiRequest<unknown>("/api/profile", { method: "PUT", body: JSON.stringify(profile) });
  if (!isProfileState(state)) throw new Error("Invalid response from server");
  notifyProfileChanged();
  return state;
}

/** Tell other parts of the page (such as the sidebar) to reload the profile. */
export function notifyProfileChanged(): void {
  window.dispatchEvent(new Event(PROFILE_UPDATED_EVENT));
}

export function subscribeToProfileChanges(onChange: () => void): () => void {
  window.addEventListener(PROFILE_UPDATED_EVENT, onChange);
  return () => window.removeEventListener(PROFILE_UPDATED_EVENT, onChange);
}

// ---- One-time move of a profile saved in this browser before profiles moved to the server.

function str(value: unknown): string {
  return typeof value === "string" ? value.trim() : "";
}
function link(value: unknown): string {
  return safeProfileUrl(str(value)) ?? "";
}
function monthValue(value: unknown): string {
  return /^\d{4}-\d{2}$/.test(str(value)) ? str(value) : "";
}
function list(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value) ? value.filter(isRecord) : [];
}

function fromLegacy(old: Record<string, unknown>, options: ProfileOptions): UserProfile {
  const names = str(old.fullName).split(/\s+/).filter(Boolean);
  const extras = isRecord(old.extras) ? old.extras : {};
  const levels = ["basic", "conversational", "fluent", "native"];
  const extra = (section: string) => list(extras[section]).map((entry) => ({
    id: crypto.randomUUID(), title: str(entry.title), description: str(entry.description), url: link(entry.url),
  }));
  return {
    ...createEmptyProfile(),
    firstName: str(old.firstName) || names[0] || "",
    lastName: str(old.lastName) || names.slice(1).join(" "),
    headline: str(old.headline), email: str(old.email), phone: str(old.phone).slice(0, 30),
    town: str(old.city), address: str(old.address), address2: str(old.address2), postalCode: str(old.postalCode),
    birthday: /^\d{4}-\d{2}-\d{2}$/.test(str(old.birthday)) ? str(old.birthday) : "",
    jobSearchStatus: options.jobSearchStatus.includes(str(old.jobSearchStatus)) ? str(old.jobSearchStatus) : "Not specified",
    bio: str(old.bio), lookingFor: str(old.lookingFor),
    linkedInUrl: link(old.linkedInUrl), websiteUrl: link(old.websiteUrl), githubUrl: link(old.githubUrl),
    skills: Array.isArray(old.skills) ? old.skills.filter((s): s is string => typeof s === "string").slice(0, 30) : [],
    experience: list(old.experience).map((entry) => ({
      id: crypto.randomUUID(), role: str(entry.role), company: str(entry.company), area: "",
      employmentType: options.employmentTypes.includes(str(entry.employmentType)) ? str(entry.employmentType) : "",
      region: "", startDate: monthValue(entry.startDate), endDate: monthValue(entry.endDate),
      current: !str(entry.endDate) && Boolean(str(entry.startDate)), description: str(entry.description),
    })),
    education: list(old.education).map((entry) => ({
      id: crypto.randomUUID(), level: "", field: str(entry.qualification), institution: str(entry.school),
      result: "", status: "completed", startYear: monthValue(entry.startDate).slice(0, 4),
      endYear: monthValue(entry.endDate).slice(0, 4), description: str(entry.description),
    })),
    languages: list(extras.Languages).map((entry) => ({
      id: crypto.randomUUID(), language: str(entry.title),
      level: levels.find((level) => str(entry.description).toLowerCase().includes(level)) ?? "",
    })),
    projects: list(extras.Projects).map((entry) => ({
      id: crypto.randomUUID(), name: str(entry.title), description: str(entry.description),
      websiteUrl: link(entry.url), githubUrl: "",
    })),
    extras: { Volunteering: extra("Volunteering"), Awards: extra("Awards"), Publications: extra("Publications"), Patents: extra("Patents") },
  };
}

/**
 * If this browser still holds a profile from before profiles were saved on the server,
 * and the server has none yet, upload it once and remove the browser copy.
 * Returns the new state, or null when there was nothing to move.
 */
export async function moveBrowserProfileToServer(current: ProfileState, options: ProfileOptions): Promise<ProfileState | null> {
  if (current.updatedAt) return null;
  const stored = localStorage.getItem(LEGACY_STORAGE_KEY);
  if (!stored) return null;
  let parsed: unknown;
  try { parsed = JSON.parse(stored); } catch { return null; }
  if (!isRecord(parsed)) return null;
  const state = await saveProfile(fromLegacy(parsed, options));
  localStorage.removeItem(LEGACY_STORAGE_KEY);
  return state;
}

export function profileCompletion(profile: UserProfile): number {
  const sections = [
    profile.firstName.trim() && profile.lastName.trim(), profile.email.trim(), profile.whatsapp.trim(),
    profile.region, profile.headline.trim(), profile.bio.trim(), profile.lookingFor.trim(),
    profile.skills.length, profile.experience.length, profile.education.length, profile.languages.length,
  ];
  return Math.round(sections.filter(Boolean).length / sections.length * 100);
}

export function safeProfileUrl(value: string): string | undefined {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : undefined;
  } catch { return undefined; }
}
