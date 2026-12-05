"use client";

import { Popover } from "@base-ui/react/popover";
import { SlidersHorizontal } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { DocumentKind, DocumentSource } from "@/types/document";

type Props = {
  kind: DocumentKind;
  source: DocumentSource | "all";
  view: "grid" | "list";
  onSourceChange: (source: DocumentSource | "all") => void;
  onViewChange: (view: "grid" | "list") => void;
};

export default function DocumentFilters({ kind, source, view, onSourceChange, onViewChange }: Props) {
  const isDarkMode = useDashboardTheme();
  const border = isDarkMode ? "border-zinc-700" : "border-zinc-200";
  const isTranscript = kind === "academic-transcript";
  const sourceOptions: { value: DocumentSource | "all"; label: string }[] = [
    { value: "uploaded", label: isTranscript ? "My transcripts"
      : kind === "resume" ? "My resumes" : "My cover letters" },
    ...(!isTranscript ? [{ value: "generated" as const,
      label: kind === "resume" ? "Generated resumes" : "Generated cover letters" }] : []),
    { value: "all", label: "All" },
  ];
  return (
    <Popover.Root>
      <Popover.Trigger aria-label="Document filters"
        className={`flex size-10 items-center justify-center rounded-full border focus-visible:outline-2 focus-visible:outline-blue-600 ${border}`}>
        <SlidersHorizontal size={17} aria-hidden="true" />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Positioner align="end" sideOffset={6} className="z-40">
          <Popover.Popup data-dashboard
            className={`w-52 rounded-xl border p-4 shadow-lg ${border} ${isDarkMode ? "bg-zinc-900 text-white" : "bg-white text-black"}`}>
            <Popover.Title className="sr-only">Document filters</Popover.Title>
            <fieldset>
              <legend className={`text-xs ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>
                {isTranscript ? "Transcript source" : kind === "resume" ? "Resume type" : "Cover letter type"}
              </legend>
              <div className="mt-3 space-y-3">
                {sourceOptions.map((option) => (
                  <label key={option.value} className="flex cursor-pointer items-center justify-between gap-3 text-sm">
                    {option.label}
                    <input type="radio" name="document-source" value={option.value}
                      checked={source === option.value} onChange={() => onSourceChange(option.value)}
                      className="size-4 accent-black" />
                  </label>
                ))}
              </div>
            </fieldset>
            <fieldset className="mt-6">
              <legend className={`text-xs ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>View</legend>
              <div className="mt-3 space-y-3">
                {(["grid", "list"] as const).map((option) => (
                  <label key={option} className="flex cursor-pointer items-center justify-between text-sm capitalize">
                    {option}
                    <input type="radio" name="document-view" value={option}
                      checked={view === option} onChange={() => onViewChange(option)}
                      className="size-4 accent-black" />
                  </label>
                ))}
              </div>
            </fieldset>
          </Popover.Popup>
        </Popover.Positioner>
      </Popover.Portal>
    </Popover.Root>
  );
}
