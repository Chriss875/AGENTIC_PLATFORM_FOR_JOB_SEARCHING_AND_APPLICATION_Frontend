"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { JobPreferences, PreferenceProject } from "@/types/job-preferences";
import {
  createEmptyPreferences,
  emptyOptions,
  loadJobPreferences,
  loadPreferenceOptions,
  saveJobPreferences,
  type PreferenceOptions,
} from "@/lib/job-preferences-storage";

import RolePreferences from "./role-preference";
import PreferenceCard from "./preference-card";
import EmployerPreferences from "./employer-preferences";
import LocationPreferences from "./location-preferences";
import AgentPreferences from "./agent-preferences";
import { usePreferenceInputClass } from "./preference-fields";

const projectFields = [
  { key: "name", label: "Project name", placeholder: "For example, Scholarship portal" },
  { key: "websiteUrl", label: "Website URL", placeholder: "https://your-project.com" },
  { key: "githubUrl", label: "GitHub URL", placeholder: "https://github.com/username/project" },
] as const;

export default function JobPreferencesForm() {
  const isDarkMode = useDashboardTheme();
  const inputClass = usePreferenceInputClass();
  const [preferences, setPreferences] = useState<JobPreferences>(createEmptyPreferences);
  const [savedPreferences, setSavedPreferences] = useState<JobPreferences>(createEmptyPreferences);
  const [isLoading, setIsLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadAttempt, setLoadAttempt] = useState(0);
  const [isSaving, setIsSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);
  const [options, setOptions] = useState<PreferenceOptions>(emptyOptions);

  useEffect(() => {
    let cancelled = false;
    Promise.all([loadJobPreferences(), loadPreferenceOptions()])
      .then(([saved, suggestions]) => {
        if (cancelled) return;
        setPreferences(saved);
        setSavedPreferences(saved);
        setOptions(suggestions);
      })
      .catch(() => {
        if (!cancelled) setLoadFailed(true);
      })
      .finally(() => {
        if (!cancelled) setIsLoading(false);
      });
    return () => { cancelled = true; };
  }, [loadAttempt]);

  function updatePreference<K extends keyof JobPreferences>(
    field: K, value: JobPreferences[K],
  ) {
    setPreferences((previous) => ({ ...previous, [field]: value }));
    setMessage("");
    setError("");
  }

  function updateProject(
    id: string, field: Exclude<keyof PreferenceProject, "id">, value: string,
  ) {
    setPreferences((previous) => ({
      ...previous,
      projects: previous.projects.map((project) =>
        project.id === id ? { ...project, [field]: value } : project),
    }));
    setMessage("");
    setError("");
  }

  function addProject() {
    setPreferences((previous) => ({
      ...previous,
      projects: [...previous.projects, {
        id: crypto.randomUUID(), name: "", description: "", websiteUrl: "", githubUrl: "",
      }],
    }));
    setMessage("");
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isSaving) return;
    const form = event.currentTarget;
    setError("");
    setMessage("");

    for (const [index, project] of preferences.projects.entries()) {
      if (!project.githubUrl.trim()) continue;
      const url = new URL(project.githubUrl);
      if (url.hostname !== "github.com" && url.hostname !== "www.github.com") {
        setError(`Project ${index + 1}: enter a github.com link in the GitHub field, or leave it empty.`);
        (form.elements.namedItem(`${project.id}-githubUrl`) as HTMLInputElement | null)?.focus();
        return;
      }
    }

    setIsSaving(true);
    try {
      const saved = await saveJobPreferences(preferences);
      setPreferences(saved);
      setSavedPreferences(saved);
      setMessage("Preferences saved.");
    } catch (caught) {
      setError(`Preferences could not be saved${caught instanceof Error ? `: ${caught.message}` : ""}. Your changes are still here; please try again.`);
    } finally {
      setIsSaving(false);
    }
  }

  function resetChanges() {
    setPreferences(savedPreferences);
    setRevision((previous) => previous + 1);
    setError("");
    setMessage("Restored your last saved preferences.");
  }

  const mutedClass = isDarkMode ? "text-zinc-400" : "text-zinc-600";
  const borderClass = isDarkMode ? "border-zinc-700" : "border-zinc-300";
  const secondaryButtonClass = `inline-flex h-11 shrink-0 items-center justify-center rounded-xl border px-4 text-sm leading-5 font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-40 ${borderClass}`;

  if (isLoading) {
    return <p role="status" className={`text-sm ${mutedClass}`}>Loading preferences…</p>;
  }

  // Never show an empty, savable form when loading failed: saving it would
  // overwrite the user's real preferences with blanks.
  if (loadFailed) {
    return (
      <div role="alert" className="max-w-3xl space-y-4">
        <p className={`text-sm ${isDarkMode ? "text-red-400" : "text-red-600"}`}>
          We couldn’t load your preferences because the server isn’t reachable.
          Your saved preferences are safe.
        </p>
        <button type="button" onClick={() => {
            setLoadFailed(false);
            setIsLoading(true);
            setLoadAttempt((attempt) => attempt + 1);
          }}
          className={secondaryButtonClass}>Try again</button>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-3xl pb-8" aria-label="Job preferences">
      <fieldset disabled={isSaving} className="min-w-0 space-y-6">
        <div key={revision} className="space-y-6">
          <RolePreferences preferences={preferences} options={options} onChange={updatePreference} />

          <EmployerPreferences preferences={preferences} options={options} onChange={updatePreference} />
          <LocationPreferences preferences={preferences} options={options} onChange={updatePreference} />
          <AgentPreferences preferences={preferences} options={options} onChange={updatePreference} />
        </div>

        <PreferenceCard labelledBy="projects-heading">
          <h2 id="projects-heading" className="flex flex-wrap items-center gap-3 text-xl font-medium">
            Projects
            <span className={`rounded-full border px-2.5 py-1 text-xs font-normal leading-none ${borderClass} ${mutedClass}`}>Optional</span>
          </h2>
          <p className={`mt-2 text-sm leading-6 ${mutedClass}`}>
            Share work you are proud of. All project fields are optional.
            You can add a website link, a GitHub link, or both.
          </p>
          <div className="mt-5 space-y-5">
            {preferences.projects.map((project, index) => (
              <fieldset key={project.id} className={`min-w-0 rounded-xl border p-4 ${borderClass}`}>
                <legend className="px-2 text-sm font-medium">Project {index + 1}</legend>
                <div className="space-y-4">
                  {projectFields.map(({ key, label, placeholder }) => (
                    <div key={key}>
                      <label htmlFor={`${project.id}-${key}`} className="text-sm font-medium">{label}</label>
                      <input id={`${project.id}-${key}`} name={`${project.id}-${key}`}
                        type={key === "name" ? "text" : "url"}
                        pattern={key === "name" ? undefined : "https?://.+"}
                        title={key === "name" ? undefined : "Enter a complete http:// or https:// URL."}
                        placeholder={placeholder} value={project[key]}
                        onChange={(event) => updateProject(project.id, key, event.target.value)}
                        className={`mt-2 ${inputClass}`} />
                    </div>
                  ))}
                  <div>
                    <label htmlFor={`${project.id}-description`} className="text-sm font-medium">Description</label>
                    <textarea id={`${project.id}-description`} rows={3}
                      value={project.description}
                      onChange={(event) => updateProject(project.id, "description", event.target.value)}
                      className={`mt-2 resize-y ${inputClass}`} />
                  </div>
                  <button type="button"
                    onClick={() => updatePreference("projects", preferences.projects.filter((item) => item.id !== project.id))}
                    className={`rounded-lg px-2 py-1 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 ${isDarkMode ? "text-red-400" : "text-red-600"}`}>
                    Remove project {index + 1}
                  </button>
                </div>
              </fieldset>
            ))}
          </div>
          <button type="button" onClick={addProject} className={`mt-5 ${secondaryButtonClass}`}>Add project</button>
        </PreferenceCard>

        <div className={`border-t pt-6 ${borderClass}`}>
        
          <div className="flex flex-wrap gap-3">
            <button type="submit"
              className={`inline-flex h-11 shrink-0 items-center justify-center rounded-xl border bg-black px-5 text-sm leading-5 font-medium text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-wait disabled:opacity-50 ${isDarkMode ? "border-zinc-500" : "border-black"}`}>
              {isSaving ? "Saving…" : "Save preferences"}
            </button>
            <button type="button" onClick={resetChanges} className={secondaryButtonClass}>Reset changes</button>
          </div>
        </div>
      </fieldset>

      <p role="status" className={`mt-3 text-sm ${mutedClass}`}>{message}</p>
      {error && <p role="alert" className={`mt-3 text-sm ${isDarkMode ? "text-red-400" : "text-red-600"}`}>{error}</p>}
    </form>
  );
}
