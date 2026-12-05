"use client";

import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { DocumentKind } from "@/types/document";

const categories = [
  { value: "resume", label: "Resumes" },
  { value: "cover-letter", label: "Cover Letters" },
  { value: "academic-transcript", label: "Academic Transcript" },
] as const;

export default function DocumentCategorySwitch({
  value, onChange,
}: {
  value: DocumentKind;
  onChange: (value: DocumentKind) => void;
}) {
  const isDarkMode = useDashboardTheme();
  const activeIndex = categories.findIndex((category) => category.value === value);

  return (
    <div role="group" aria-label="Document category"
      className={`relative isolate grid w-full grid-cols-3 rounded-full p-1 sm:w-[416px] sm:shrink-0 ${isDarkMode ? "bg-zinc-800" : "bg-zinc-100"}`}>
      <span aria-hidden="true"
        className="pointer-events-none absolute inset-y-1 left-1 w-[calc((100%_-_8px)/3)] rounded-full border border-zinc-200 bg-white shadow-sm transition-transform duration-200 motion-reduce:transition-none"
        style={{ transform: `translateX(${activeIndex * 100}%)` }} />
      {categories.map((category) => (
        <button key={category.value} type="button" data-no-hover-fade
          aria-pressed={value === category.value}
          onClick={() => onChange(category.value)}
          className={`relative rounded-full px-2 py-2 text-xs font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 sm:whitespace-nowrap ${value === category.value
            ? "text-black" : isDarkMode ? "text-zinc-300" : "text-zinc-500"}`}>
          {category.label}
        </button>
      ))}
    </div>
  );
}
