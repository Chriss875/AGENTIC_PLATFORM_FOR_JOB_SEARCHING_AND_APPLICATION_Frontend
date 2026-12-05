import type { JobPreferences } from "@/types/job-preferences";

const STORAGE_KEY = "job-preferences:v1";

export function createEmptyPreferences(): JobPreferences {
  return {
    areas: [], roleTitles: [], levels: [], employmentTypes: [],
    industries: [], targetCompanies: [], sectorNotes: "",
    locations: [], workModes: [], projects: [],
  };
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isPreferences(value: unknown): value is JobPreferences {
  if (!isRecord(value)) return false;
  const arrayFields = [
    "areas", "roleTitles", "levels", "employmentTypes", "industries",
    "targetCompanies", "locations", "workModes",
  ];
  return arrayFields.every((key) =>
    Array.isArray(value[key]) && value[key].every((item: unknown) => typeof item === "string"),
  ) && typeof value.sectorNotes === "string" && Array.isArray(value.projects)
    && value.projects.every((project: unknown) => isRecord(project)
      && ["id", "name", "description", "websiteUrl", "githubUrl"].every(
        (key) => typeof project[key] === "string",
      ))
    && new Set(value.projects.map((project) => project.id)).size === value.projects.length;
}

// Browser-only demo storage. Replace these functions with Python API calls later.
export async function loadJobPreferences(): Promise<JobPreferences> {
  const stored = localStorage.getItem(STORAGE_KEY);
  if (stored === null) return createEmptyPreferences();
  const parsed: unknown = JSON.parse(stored);
  if (!isPreferences(parsed)) throw new Error("Invalid saved preferences");
  return parsed;
}

export async function saveJobPreferences(preferences: JobPreferences): Promise<void> {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(preferences));
}
