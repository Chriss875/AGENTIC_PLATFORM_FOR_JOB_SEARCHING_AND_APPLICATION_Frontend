"use client";

import { Info, ScanLine } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { Popover } from "@base-ui/react/popover";
import type { JobMatchAnalysis } from "@/types/job-match";

export default function JobMatchCard({ analysis }: { analysis?: JobMatchAnalysis }) {
  const dark = useDashboardTheme();
  const ready = analysis?.status === "ready" && Number.isFinite(analysis.score)
    && analysis.score >= 0 && analysis.score <= 100;
  const score = ready ? Math.round(analysis.score) : null;
  const label = score === null ? "Awaiting analysis" : score >= 80 ? "Strong match" : score >= 60 ? "Good match" : "Partial match";
  const explanation = analysis?.explanation || "Your job match score will appear after your CV or resume and profile have been analyzed against this job. This is a fit indicator, not a hiring probability.";

  return <section aria-label="Job match score"
    className={`w-full rounded-2xl border p-4 transition-[background-color,border-color,box-shadow] duration-150 motion-reduce:transition-none ${dark ? "border-zinc-700 bg-zinc-900 hover:border-zinc-500 hover:bg-zinc-800" : "border-zinc-200 bg-white hover:border-teal-200 hover:bg-zinc-50 hover:shadow-sm"}`}>
    <div className="flex items-center justify-between gap-2">
      <h3 className={`text-xs font-medium ${dark ? "text-zinc-300" : "text-zinc-600"}`}>Job match</h3>
      <Popover.Root>
        <Popover.Trigger aria-label="About this job match score"
          className={`flex size-6 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600 ${dark ? "text-zinc-400" : "text-zinc-500"}`}>
          <Info size={14} aria-hidden="true" />
        </Popover.Trigger>
        <Popover.Portal><Popover.Positioner side="bottom" align="end" sideOffset={8} className="z-50">
          <Popover.Popup className={`max-w-64 rounded-xl border p-3 text-xs leading-5 shadow-md ${dark ? "border-zinc-700 bg-zinc-900 text-zinc-200" : "border-zinc-200 bg-white text-zinc-700"}`}>
            <Popover.Title className="mb-1 font-semibold">About this score</Popover.Title>
            <Popover.Description>{explanation}</Popover.Description>
          </Popover.Popup>
        </Popover.Positioner></Popover.Portal>
      </Popover.Root>
    </div>
    <div className="mt-3 flex items-center gap-4">
      {score !== null ? <div className="relative size-16 shrink-0" role="meter" aria-label={analysis?.status === "ready" && analysis.source === "demo" ? "Preview job match" : "Job match"} aria-valuemin={0} aria-valuemax={100} aria-valuenow={score}>
        <svg viewBox="0 0 64 64" className="size-16 -rotate-90" aria-hidden="true">
          <circle cx="32" cy="32" r="28" fill="none" strokeWidth="4" className={dark ? "stroke-zinc-700" : "stroke-zinc-100"} />
          <circle cx="32" cy="32" r="28" fill="none" strokeWidth="4" pathLength="100" strokeDasharray={`${score} 100`} strokeLinecap="round" className={dark ? "stroke-teal-400" : "stroke-teal-600"} />
        </svg>
        <span className="absolute inset-0 flex items-center justify-center text-2xl font-semibold tracking-tight tabular-nums" aria-hidden="true">{score}<span className="ml-0.5 text-xs font-medium">%</span></span>
      </div> : <div className={`flex size-16 shrink-0 items-center justify-center rounded-full ${dark ? "bg-zinc-800 text-zinc-400" : "bg-zinc-50 text-zinc-400"}`}><ScanLine size={25} strokeWidth={1.5} aria-hidden="true" /></div>}
      <div className="min-w-0">
        <p className={`text-sm font-semibold ${score !== null ? dark ? "text-teal-300" : "text-teal-800" : dark ? "text-zinc-200" : "text-zinc-800"}`}>{label}</p>
        <p className={`mt-1 text-xs leading-4 ${dark ? "text-zinc-400" : "text-zinc-500"}`}>{ready && analysis.source === "demo" ? "Preview score" : "Resume & profile"}</p>
      </div>
    </div>
  </section>;
}
