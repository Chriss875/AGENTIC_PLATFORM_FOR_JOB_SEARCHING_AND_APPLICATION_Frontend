"use client";

import type { JobPreferences, UpdatePreference } from "@/types/job-preferences";
import type { PreferenceOptions } from "@/lib/job-preferences-storage";
import PreferenceCard from "./preference-card";
import { CheckboxGroup, RadioGroup, TagField, usePreferenceInputClass } from "./preference-fields";

export default function EmployerPreferences({ preferences, options, onChange }: {
  preferences: JobPreferences;
  options: PreferenceOptions;
  onChange: UpdatePreference;
}) {
  const inputClass = usePreferenceInputClass();
  return (
    <PreferenceCard labelledBy="company-heading">
      <h2 id="company-heading" className="text-xl font-medium">Company</h2>
      <div className="mt-5 space-y-6">
        <CheckboxGroup label="Employer types" options={options.choices.employerTypes}
          values={preferences.employerTypes} onChange={(values) => onChange("employerTypes", values)} />
        <TagField label="Industries" options={options.industries}
          values={preferences.industries} onChange={(values) => onChange("industries", values)} />
        <TagField label="Target companies" options={options.targetCompanies}
          values={preferences.targetCompanies} onChange={(values) => onChange("targetCompanies", values)} />
        <TagField label="Companies to avoid" options={options.targetCompanies}
          values={preferences.avoidCompanies} onChange={(values) => onChange("avoidCompanies", values)} />
        <RadioGroup label="Recruitment agencies and jobs that hide the employer"
          options={options.choices.agencyPolicy} value={preferences.agencyPolicy}
          onChange={(value) => onChange("agencyPolicy", value)} />
        <div>
          <label htmlFor="sector-notes" className="text-sm font-medium">Notes on sectors</label>
          <textarea id="sector-notes" rows={3} value={preferences.sectorNotes}
            onChange={(event) => onChange("sectorNotes", event.target.value)}
            placeholder="Add details about the sectors you prefer."
            className={`mt-2 resize-y ${inputClass}`} />
        </div>
      </div>
    </PreferenceCard>
  );
}
