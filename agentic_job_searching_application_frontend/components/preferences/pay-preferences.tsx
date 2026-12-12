"use client";

import type { JobPreferences, UpdatePreference } from "@/types/job-preferences";
import type { PreferenceOptions } from "@/lib/job-preferences-storage";
import PreferenceCard from "./preference-card";
import { SelectField, ToggleField } from "./preference-fields";

const currencies = [
  { value: "TZS", label: "TZS (Tanzanian shilling)" },
  { value: "USD", label: "USD (NGO, UN and international roles)" },
];

export default function PayPreferences({ preferences, options, onChange }: {
  preferences: JobPreferences;
  options: PreferenceOptions;
  onChange: UpdatePreference;
}) {
  const amounts = options.choices.salary[preferences.salaryCurrency] ?? [];
  const amountOptions = amounts.map((amount) => ({
    value: String(amount),
    label: amount === 0 ? "Any" : `${preferences.salaryCurrency} ${amount.toLocaleString("en-US")}+`,
  }));

  return (
    <PreferenceCard labelledBy="pay-heading">
      <h2 id="pay-heading" className="text-xl font-medium">Pay</h2>
      <div className="mt-5 space-y-6">
        <SelectField label="Currency" options={currencies} value={preferences.salaryCurrency}
          onChange={(value) => {
            onChange("salaryCurrency", value as JobPreferences["salaryCurrency"]);
            onChange("salaryMin", 0); // amounts differ per currency
          }} />
        <SelectField label="Minimum monthly salary (gross)" options={amountOptions}
          value={String(preferences.salaryMin)} onChange={(value) => onChange("salaryMin", Number(value))}
          hint="Used to rank jobs. Most Tanzanian job ads don't show a salary." />
        <ToggleField label="Include jobs that don't show a salary"
          hint="Recommended: only about 6% of ads state the pay."
          checked={preferences.includeNoSalary} onChange={(checked) => onChange("includeNoSalary", checked)} />
      </div>
    </PreferenceCard>
  );
}
