import { extraProfileSections, type UserProfile } from "@/types/profile";

const STORAGE_KEY = "user-profile:v1";
const PROFILE_UPDATED_EVENT = "user-profile-updated";

export function createEmptyProfile(): UserProfile {
  return {
    fullName: "", headline: "", email: "", phone: "", city: "", country: "",
    firstName: "", lastName: "", birthday: "",
    address: "", address2: "", postalCode: "",
    jobSearchStatus: "Not specified", bio: "", lookingFor: "",
    linkedInUrl: "", websiteUrl: "", githubUrl: "", skills: [], experience: [], education: [],
    extras: { Languages: [], Projects: [], Volunteering: [], Awards: [], Publications: [], Patents: [] },
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function hasStrings(value: unknown, keys: string[]): boolean {
  return isRecord(value) && keys.every((key) => typeof value[key] === "string");
}

function validEntries(value: unknown, keys: string[]): boolean {
  return Array.isArray(value) && value.every((entry) => hasStrings(entry, keys))
    && new Set(value.map((entry) => entry.id)).size === value.length;
}

function isProfile(value: unknown): value is UserProfile {
  if (!isRecord(value)) return false;
  const scalarKeys = Object.keys(createEmptyProfile()).filter((key) => !["skills", "experience", "education", "extras"].includes(key));
  const extras = value.extras;
  return hasStrings(value, scalarKeys)
    && Array.isArray(value.skills) && value.skills.every((skill) => typeof skill === "string")
    && validEntries(value.experience, ["id", "role", "company", "employmentType", "startDate", "endDate", "description"])
    && validEntries(value.education, ["id", "school", "qualification", "startDate", "endDate", "description"])
    && isRecord(extras) && extraProfileSections.every((section) => validEntries(extras[section], ["id", "title", "description", "url"]));
}

export async function loadProfile(): Promise<UserProfile> {
  const stored = localStorage.getItem(STORAGE_KEY);
  if (!stored) return createEmptyProfile();
  const parsed: unknown = JSON.parse(stored);
  if (!isRecord(parsed)) throw new Error("The saved profile could not be read.");
  // Preserve profiles saved before Personal Info had separate name/address fields.
  const nameParts = typeof parsed.fullName === "string" ? parsed.fullName.trim().split(/\s+/) : [];
  const migrated = { ...createEmptyProfile(), firstName: nameParts[0] ?? "", lastName: nameParts.slice(1).join(" "), ...parsed };
  if (!isProfile(migrated)) throw new Error("The saved profile could not be read.");
  return migrated;
}

export function saveProfile(profile: UserProfile): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(profile));
  window.dispatchEvent(new Event(PROFILE_UPDATED_EVENT));
}

export function subscribeToProfileChanges(onChange: () => void): () => void {
  const onStorage = (event: StorageEvent) => {
    if (event.key === STORAGE_KEY || event.key === null) onChange();
  };
  window.addEventListener(PROFILE_UPDATED_EVENT, onChange);
  window.addEventListener("storage", onStorage);
  return () => {
    window.removeEventListener(PROFILE_UPDATED_EVENT, onChange);
    window.removeEventListener("storage", onStorage);
  };
}

export function profileCompletion(profile: UserProfile): number {
  const sections = [profile.fullName.trim(), profile.headline.trim(), profile.email.trim(),
    profile.city.trim() && profile.country.trim(), profile.bio.trim(), profile.lookingFor.trim(),
    profile.linkedInUrl.trim() || profile.websiteUrl.trim() || profile.githubUrl.trim(),
    profile.skills.length, profile.experience.length, profile.education.length];
  return Math.round(sections.filter(Boolean).length / sections.length * 100);
}

export function safeProfileUrl(value: string): string | undefined {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : undefined;
  } catch { return undefined; }
}
