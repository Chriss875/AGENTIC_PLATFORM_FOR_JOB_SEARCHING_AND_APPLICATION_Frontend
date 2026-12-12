import type { JobPreferences } from "@/types/job-preferences";

export function createEmptyPreferences(): JobPreferences {
  return {
    areas: [], roleTitles: [], levels: [], employmentTypes: [],
    industries: [], targetCompanies: [], sectorNotes: "",
    locations: [], workModes: [], projects: [],
    employerTypes: [], avoidCompanies: [], agencyPolicy: "include_notify",
    relocation: "no", fieldWork: false,
    salaryCurrency: "TZS", salaryMin: 0, includeNoSalary: true,
    applyMode: "ask_whatsapp", minMatch: 70, weeklyCap: 10, alertTiming: "instant",
    language: "sw", quietStart: "21:00", quietEnd: "07:00", closingSoon: true,
    dealbreakers: [],
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isPreferences(value: unknown): value is JobPreferences {
  if (!isRecord(value)) return false;
  const arrayFields = [
    "areas", "roleTitles", "levels", "employmentTypes", "industries",
    "targetCompanies", "locations", "workModes", "employerTypes", "avoidCompanies", "dealbreakers",
  ];
  const stringFields = ["agencyPolicy", "relocation", "applyMode", "alertTiming", "language", "quietStart", "quietEnd"];
  const numberFields = ["salaryMin", "minMatch", "weeklyCap"];
  const booleanFields = ["fieldWork", "includeNoSalary", "closingSoon"];
  if (!stringFields.every((key) => typeof value[key] === "string")
    || !numberFields.every((key) => typeof value[key] === "number")
    || !booleanFields.every((key) => typeof value[key] === "boolean")
    || (value.salaryCurrency !== "TZS" && value.salaryCurrency !== "USD")) return false;
  return arrayFields.every((key) =>
    Array.isArray(value[key]) && value[key].every((item: unknown) => typeof item === "string"),
  ) && typeof value.sectorNotes === "string" && Array.isArray(value.projects)
    && value.projects.every((project: unknown) => isRecord(project)
      && ["id", "name", "description", "websiteUrl", "githubUrl"].every(
        (key) => typeof project[key] === "string",
      ))
    && new Set(value.projects.map((project) => project.id)).size === value.projects.length;
}

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:5001";
// Placeholder identity until login exists; the backend keys saved data on it.
const USER_ID = "demo-user";

export type Choice = { value: string; label: string };

export type PreferenceChoices = {
  employerTypes: string[];
  dealbreakers: string[];
  agencyPolicy: Choice[];
  relocation: Choice[];
  applyMode: Choice[];
  alertTiming: Choice[];
  language: Choice[];
  minMatch: number[];
  weeklyCap: number[];
  salary: Record<"TZS" | "USD", number[]>;
};

export const emptyOptions: PreferenceOptions = {
  areas: [], roleTitles: [], industries: [], targetCompanies: [], locations: [],
  roleTitlesByArea: {}, roleTitleAliases: {},
  choices: {
    employerTypes: [], dealbreakers: [], agencyPolicy: [], relocation: [], applyMode: [],
    alertTiming: [], language: [], minMatch: [], weeklyCap: [], salary: { TZS: [], USD: [] },
  },
};

export type PreferenceOptions = Record<
  "areas" | "roleTitles" | "industries" | "targetCompanies" | "locations", string[]
> & {
  /** Role titles grouped by the area they belong to. */
  roleTitlesByArea: Record<string, string[]>;
  /** Alternative search words (for example Swahili) keyed by English title. */
  roleTitleAliases: Record<string, string[]>;
  /** Fixed choices for checkboxes, radios and selects. */
  choices: PreferenceChoices;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", "X-User-Id": USER_ID },
  }).catch(() => {
    throw new Error("the server could not be reached");
  });
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const message = isRecord(body) && typeof body.error === "string" ? body.error : "Request failed";
    throw new Error(message);
  }
  return body as T;
}

export async function loadPreferenceOptions(): Promise<PreferenceOptions> {
  return request<PreferenceOptions>("/api/taxonomy");
}

export async function loadJobPreferences(): Promise<JobPreferences> {
  const { preferences } = await request<{ preferences: unknown }>("/api/preferences");
  if (!isPreferences(preferences)) throw new Error("Invalid saved preferences");
  return preferences;
}

export async function saveJobPreferences(preferences: JobPreferences): Promise<JobPreferences> {
  const { preferences: saved } = await request<{ preferences: unknown }>("/api/preferences", {
    method: "PUT",
    body: JSON.stringify(preferences),
  });
  if (!isPreferences(saved)) throw new Error("Invalid response from server");
  return saved;
}
