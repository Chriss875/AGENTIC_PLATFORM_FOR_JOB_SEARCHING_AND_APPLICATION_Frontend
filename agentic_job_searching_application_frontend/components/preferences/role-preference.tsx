"use client";

import type { RolePreferences as RoleValues } from "@/types/job-preferences";
import { CheckboxGroup, TagField } from "./preference-fields";
import type { PreferenceOptions } from "@/lib/job-preferences-storage";
import PreferenceCard from "./preference-card";

type Props = {
  preferences: RoleValues;
  options: Pick<PreferenceOptions, "areas" | "roleTitles" | "roleTitlesByArea" | "roleTitleAliases">;
  onChange: (field: keyof RoleValues, values: string[]) => void;
};

export default function RolePreferences({ preferences, options, onChange }: Props) {
  // Show titles for the chosen areas; with none chosen (or only custom areas) show them all.
  const areaTitles = preferences.areas.flatMap((area) => options.roleTitlesByArea[area] ?? []);
  const titleOptions = areaTitles.length > 0 ? Array.from(new Set(areaTitles)) : options.roleTitles;

  return (
    <PreferenceCard labelledBy="role-heading">
      <h2 id="role-heading" className="text-xl font-medium">Role</h2>
      <div className="mt-5 space-y-6">
        <TagField label="Areas" options={options.areas}
          values={preferences.areas} onChange={(values) => onChange("areas", values)} />
        <TagField label="Role titles" options={titleOptions} aliases={options.roleTitleAliases}
          values={preferences.roleTitles} onChange={(values) => onChange("roleTitles", values)} />
        <CheckboxGroup label="Experience levels"
          options={["Internship", "Entry Level / Graduate", "Junior", "Mid level", "Senior"]}
          values={preferences.levels} onChange={(values) => onChange("levels", values)} />
        <CheckboxGroup label="Employment types" options={["Full-time", "Contract", "Part-time"]}
          values={preferences.employmentTypes} onChange={(values) => onChange("employmentTypes", values)} />
      </div>
    </PreferenceCard>
  );
}
