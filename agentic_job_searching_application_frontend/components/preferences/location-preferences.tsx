"use client";

import type { JobPreferences, UpdatePreference } from "@/types/job-preferences";
import type { PreferenceOptions } from "@/lib/job-preferences-storage";
import PreferenceCard from "./preference-card";
import { CheckboxGroup, SelectField, TagField, ToggleField } from "./preference-fields";

export default function LocationPreferences({ preferences, options, onChange }: {
  preferences: JobPreferences;
  options: PreferenceOptions;
  onChange: UpdatePreference;
}) {
  return (
    <PreferenceCard labelledBy="location-heading">
      <h2 id="location-heading" className="text-xl font-medium">Location</h2>
      <div className="mt-5 space-y-6">
        <TagField label="Preferred regions" options={options.locations}
          values={preferences.locations} onChange={(values) => onChange("locations", values)} />
        <SelectField label="Willing to relocate?" options={options.choices.relocation}
          value={preferences.relocation} onChange={(value) => onChange("relocation", value)} />
        <CheckboxGroup label="Work modes" options={["On-site", "Hybrid", "Remote"]}
          values={preferences.workModes} onChange={(values) => onChange("workModes", values)} />
        <ToggleField label="Open to field or camp-based work"
          hint="Mines, plantations, field projects and rotation schedules."
          checked={preferences.fieldWork} onChange={(checked) => onChange("fieldWork", checked)} />
      </div>
    </PreferenceCard>
  );
}
