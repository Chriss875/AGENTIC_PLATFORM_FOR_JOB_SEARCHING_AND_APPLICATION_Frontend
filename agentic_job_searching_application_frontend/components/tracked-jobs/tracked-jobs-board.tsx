"use client";

import Image from "next/image";
import { useEffect, useRef, useState, type FormEvent } from "react";
import {
  BadgeCheck, Bookmark, BriefcaseBusiness, ChevronLeft, ChevronRight,
  FilePenLine, ListChecks, MessagesSquare, Send, X, type LucideIcon,
} from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import {
  applicationStages,
  type ApplicationStage,
  type TrackedJob,
} from "@/types/tracked-job";

const stageIcons = {
  saved: Bookmark,
  "needs-action": ListChecks,
  applying: FilePenLine,
  submitted: Send,
  interview: MessagesSquare,
  offer: BadgeCheck,
} satisfies Record<ApplicationStage, LucideIcon>;

function getScrollEdges(element: HTMLDivElement) {
  return {
    left: element.scrollLeft > 1,
    right: element.scrollLeft + element.clientWidth < element.scrollWidth - 1,
  };
}

export default function TrackedJobsBoard({ initialJobs }: { initialJobs: TrackedJob[] }) {
  const isDarkMode = useDashboardTheme();
  const [trackedJobs, setTrackedJobs] = useState(initialJobs);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draftStage, setDraftStage] = useState<ApplicationStage>("needs-action");
  const [message, setMessage] = useState("");
  const dialogRef = useRef<HTMLDialogElement>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const [canScroll, setCanScroll] = useState({ left: false, right: false });
  const selectedJob = trackedJobs.find((item) => item.id === selectedId);
  const borderClass = isDarkMode ? "border-zinc-700" : "border-zinc-200";
  const mutedClass = isDarkMode ? "text-zinc-400" : "text-zinc-500";

  useEffect(() => {
    const element = scrollRef.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setCanScroll(getScrollEdges(element)));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  function openJob(item: TrackedJob) {
    setSelectedId(item.id);
    setDraftStage(item.stage);
    dialogRef.current?.showModal();
  }

  function updateStage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedJob) return;
    setTrackedJobs((previous) => previous.map((item) =>
      item.id === selectedJob.id ? { ...item, stage: draftStage } : item,
    ));
    const label = applicationStages.find((stage) => stage.id === draftStage)?.label;
    setMessage(`${selectedJob.job.title} at ${selectedJob.job.company} moved to ${label}. Demo changes reset when you leave or refresh.`);
    dialogRef.current?.close();
  }

  return (
    <div className={`min-h-full min-w-0 p-4 sm:p-6 ${isDarkMode ? "bg-zinc-950" : "bg-zinc-50"}`}>
      <div className="mb-3 flex justify-end gap-2" role="group" aria-label="Scroll job stages">
        {([
          { direction: "left", label: "Scroll stages left", Icon: ChevronLeft, distance: -296 },
          { direction: "right", label: "Scroll stages right", Icon: ChevronRight, distance: 296 },
        ] as const).map(({ direction, label, Icon, distance }) => (
          <button key={direction} type="button" aria-label={label} aria-controls="tracked-job-stages"
            disabled={!canScroll[direction]}
            onClick={() => scrollRef.current?.scrollBy({ left: distance })}
            className={`flex size-8 items-center justify-center rounded-lg border focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-30 ${borderClass} ${isDarkMode ? "bg-zinc-900" : "bg-white"}`}>
            <Icon size={16} aria-hidden="true" />
          </button>
        ))}
      </div>
      <div ref={scrollRef} id="tracked-job-stages" role="region" aria-label="Tracked job stages" tabIndex={0}
        onScroll={(event) => setCanScroll(getScrollEdges(event.currentTarget))}
        className="overflow-x-auto scroll-smooth pb-4 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden motion-reduce:scroll-auto focus-visible:outline-2 focus-visible:outline-blue-600">
        <div className="grid auto-cols-[280px] grid-flow-col items-start gap-4">
          {applicationStages.map((stage) => {
            const jobsInStage = trackedJobs.filter((item) => item.stage === stage.id);
            const StageIcon = stageIcons[stage.id];
            return (
              <section key={stage.id} aria-labelledby={`stage-${stage.id}`} className="min-w-0">
                <div className="flex items-center gap-2 px-1">
                  <StageIcon size={16} aria-hidden="true" className={`shrink-0 ${stage.dotClass}`} />
                  <h2 id={`stage-${stage.id}`} className="text-sm font-medium">{stage.label}</h2>
                  <span aria-label={`${jobsInStage.length} jobs`}
                    className={`text-sm ${mutedClass}`}>
                    {jobsInStage.length}
                  </span>
                </div>
                <ul className="mt-3 space-y-3">
                  {jobsInStage.map((item) => (
                    <li key={item.id}>
                      <button type="button" onClick={() => openJob(item)}
                        aria-haspopup="dialog"
                        className={`flex min-h-[68px] w-full items-center gap-3 rounded-2xl border px-3 py-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${borderClass} ${isDarkMode ? "bg-zinc-900" : "bg-white"}`}>
                        {item.job.companyLogo ? (
                          <Image src={item.job.companyLogo} alt="" width={32} height={32}
                            className="size-8 shrink-0 rounded-lg bg-white object-contain p-0.5" />
                        ) : (
                          <BriefcaseBusiness size={24} className="shrink-0" aria-hidden="true" />
                        )}
                        <span className="min-w-0">
                          <span className="line-clamp-2 text-sm font-medium" title={item.job.title}>{item.job.title}</span>
                          <span className={`block truncate text-xs ${mutedClass}`}>{item.job.company}</span>
                        </span>
                      </button>
                    </li>
                  ))}
                </ul>
                {jobsInStage.length === 0 && (
                  <p className={`flex h-[68px] items-center justify-center rounded-2xl border border-dashed text-sm ${isDarkMode ? "border-zinc-700" : "border-zinc-300"} ${mutedClass}`}>
                    {stage.id === "saved" ? "No saved jobs" : "No applications"}
                  </p>
                )}
              </section>
            );
          })}
        </div>
      </div>
      <p role="status" className={`text-xs ${message ? "pt-3" : "sr-only"} ${mutedClass}`}>{message}</p>

      <dialog ref={dialogRef} onClose={() => setSelectedId(null)}
        aria-labelledby="tracked-job-heading"
        className={`m-auto max-h-[85dvh] w-[calc(100%-2rem)] max-w-lg overflow-y-auto rounded-2xl border p-6 backdrop:bg-black/50 ${borderClass} ${isDarkMode ? "bg-zinc-900 text-white" : "bg-white text-black"}`}>
        {selectedJob && (
          <form onSubmit={updateStage}>
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 id="tracked-job-heading" className="text-lg font-medium">{selectedJob.job.title}</h2>
                <p className={`mt-1 text-sm ${mutedClass}`}>{selectedJob.job.company}</p>
              </div>
              <button type="button" aria-label="Close job details" onClick={() => dialogRef.current?.close()}
                className="flex size-8 shrink-0 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600">
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            <p className={`mt-4 text-sm ${mutedClass}`}>{selectedJob.job.location} · {selectedJob.job.employmentType}</p>
            <p className="mt-4 text-sm leading-6">{selectedJob.job.summary}</p>
            <label htmlFor="tracked-job-stage" className="mt-6 block text-sm font-medium">Application stage</label>
            <select id="tracked-job-stage" value={draftStage}
              onChange={(event) => {
                const stage = applicationStages.find((item) => item.id === event.target.value);
                if (stage) setDraftStage(stage.id);
              }}
              className={`mt-2 w-full rounded-xl border px-3 py-2.5 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 ${borderClass} ${isDarkMode ? "bg-zinc-950 text-white" : "bg-white text-black"}`}>
              {applicationStages.map((stage) => <option key={stage.id} value={stage.id}>{stage.label}</option>)}
            </select>
            <p className={`mt-3 text-xs ${mutedClass}`}>Demo tracking only. Changes reset when you leave or refresh.</p>
            <div className="mt-6 flex justify-end gap-3">
              <button type="button" onClick={() => dialogRef.current?.close()}
                className={`rounded-xl border px-4 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 ${borderClass}`}>Cancel</button>
              <button type="submit"
                className={`rounded-xl border bg-black px-4 py-2 text-sm text-white focus-visible:outline-2 focus-visible:outline-blue-600 ${isDarkMode ? "border-zinc-500" : "border-black"}`}>Update stage</button>
            </div>
          </form>
        )}
      </dialog>
    </div>
  );
}
