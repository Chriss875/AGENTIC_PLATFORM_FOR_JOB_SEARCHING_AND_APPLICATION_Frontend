"use client";

import type { JobPreferences, UpdatePreference } from "@/types/job-preferences";
import type { PreferenceOptions } from "@/lib/job-preferences-storage";
import PreferenceCard from "./preference-card";
import { CheckboxGroup, RadioGroup, SelectField, ToggleField, usePreferenceInputClass } from "./preference-fields";

export default function AgentPreferences({ preferences, options, onChange }: {
  preferences: JobPreferences;
  options: PreferenceOptions;
  onChange: UpdatePreference;
}) {
  const inputClass = usePreferenceInputClass();
  const { choices } = options;
  const matchOptions = choices.minMatch.map((value) => ({ value: String(value), label: `${value}% or higher` }));
  const capOptions = choices.weeklyCap.map((value) => ({
    value: String(value), label: value === 0 ? "No limit" : `${value} applications`,
  }));

  return (
    <PreferenceCard labelledBy="agent-heading">
      <h2 id="agent-heading" className="text-xl font-medium">Your job agent</h2>
      <p className="mt-2 text-sm leading-6 text-zinc-500">
        Choose how the agent works for you. It never applies to jobs that ask you to pay.
      </p>
      <div className="mt-5 space-y-6">
        <RadioGroup label="When a good job is found" options={choices.applyMode}
          value={preferences.applyMode} onChange={(value) => onChange("applyMode", value)} />
        <SelectField label="Only tell me about jobs that match" options={matchOptions}
          value={String(preferences.minMatch)} onChange={(value) => onChange("minMatch", Number(value))} />
        <SelectField label="Applications per week" options={capOptions}
          value={String(preferences.weeklyCap)} onChange={(value) => onChange("weeklyCap", Number(value))} />
        <SelectField label="WhatsApp alerts" options={choices.alertTiming}
          value={preferences.alertTiming} onChange={(value) => onChange("alertTiming", value)} />
        <SelectField label="Message language" options={choices.language}
          value={preferences.language} onChange={(value) => onChange("language", value)} />
        <div>
          <p className="text-sm font-medium">Quiet hours (no messages)</p>
          <div className="mt-2 flex items-center gap-3">
            <input type="time" aria-label="Quiet hours start" value={preferences.quietStart}
              onChange={(event) => onChange("quietStart", event.target.value)} className={inputClass} />
            <span className="text-sm">to</span>
            <input type="time" aria-label="Quiet hours end" value={preferences.quietEnd}
              onChange={(event) => onChange("quietEnd", event.target.value)} className={inputClass} />
          </div>
        </div>
        <ToggleField label="Closing-soon alerts"
          hint="Tell me about good matches that close within 48 hours."
          checked={preferences.closingSoon} onChange={(checked) => onChange("closingSoon", checked)} />
        <CheckboxGroup label="Dealbreakers (skip jobs that…)" options={choices.dealbreakers}
          values={preferences.dealbreakers} onChange={(values) => onChange("dealbreakers", values)} />
      </div>
    </PreferenceCard>
  );
}
