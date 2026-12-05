"use client";

import type { RolePreferences as RoleValues } from "@/types/job-preferences";
import { CheckboxGroup, TagField } from "./preference-fields";
import PreferenceCard from "./preference-card";

type Props = {
  preferences: RoleValues;
  onChange: (field: keyof RoleValues, values: string[]) => void;
};

export default function RolePreferences({ preferences, onChange }: Props) {
  return (
    <PreferenceCard labelledBy="role-heading">
      <h2 id="role-heading" className="text-xl font-medium">Role</h2>
      <div className="mt-5 space-y-6">
        <TagField label="Areas" options={["Engineering", "Data", "Design", "Marketing"]}
          values={preferences.areas} onChange={(values) => onChange("areas", values)} />
        <TagField label="Role titles" options={["Data Engineer", "Software Engineer", "Backend Engineer", "Frontend Engineer"]}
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
