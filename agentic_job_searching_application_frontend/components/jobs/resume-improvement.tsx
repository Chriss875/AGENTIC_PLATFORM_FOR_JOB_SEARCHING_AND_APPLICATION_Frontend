"use client";
import { useState } from "react";
import { CircleCheck, Target } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { ResumeAnalysis } from "@/types/resume-analysis";

type ResumeCardProps = {
  analysis?: ResumeAnalysis;
  onTailor?: () => void;
};

export default function ResumeImprovement({
    analysis,
    onTailor,   
}: ResumeCardProps){
    const isDarkMode = useDashboardTheme();
    const [showAll, setShowAll] = useState(false);

    if (!analysis) {
    return (
      <section>
        <h3 className="text-sm font-medium">
          Improve Your Resume
        </h3>

        <p className="mt-3 text-sm text-zinc-500">
          Analyze your resume against this job to see keyword matches.
        </p>
      </section>
    );
  }

  const keywords = analysis.keywords;
  const totalCount = keywords.length;

  const matchedCount = keywords.filter(
    (keyword) => keyword.matched
  ).length;

  const visibleKeywords = showAll
    ? keywords
    : keywords.slice(0, 4);

  const hiddenCount = totalCount - visibleKeywords.length;

  return (
    <section>
      <h3 className="text-lg font-semibold">
        Improve Your Resume
      </h3>

      <ul className="mt-5 flex flex-wrap gap-2">
        {visibleKeywords.map((keyword) => (
          <li key={keyword.id}>
            <span
              className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
              keyword.matched
              ? "border-transparent bg-[#28EC5C] text-black"
              : isDarkMode
              ? "border-zinc-700 text-zinc-100"
            : "border-zinc-200 text-zinc-900"
          }`}
            >
              {keyword.matched && (
                <CircleCheck
                  size={14}
                  className="shrink-0"
                   aria-hidden="true"
                />
              )}

              {keyword.label}

              <span className="sr-only">
                {keyword.matched
                  ? ": found in your resume"
                  : ": not found in your resume"}
              </span>
            </span>
          </li>
        ))}

        {hiddenCount > 0 && (
          <li>
            <button
              type="button"
              onClick={() => setShowAll(true)}
              aria-label={`Show ${hiddenCount} more keywords`}
              className={`rounded-full border px-3 py-1 text-xs font-medium focus-visible:outline-2 focus-visible:outline-blue-600 ${
                        isDarkMode
                        ? "border-zinc-700 text-zinc-100"
                        : "border-zinc-200 text-zinc-900"
            }`}
            >
              +{hiddenCount} more
            </button>
          </li>
        )}

        {showAll && totalCount > 4 && (
          <li>
            <button
              type="button"
              onClick={() => setShowAll(false)}
              className="rounded-full px-3 py-1 text-xs underline"
            >
              Show less
            </button>
          </li>
        )}
      </ul>

      <div className={`mt-5 rounded-xl border p-4 ${isDarkMode
        ? "border-zinc-700 bg-zinc-900 text-zinc-100"
        : "border-zinc-200 bg-white text-black"}`}>

        <div className="flex items-start gap-3">
          <Target
            size={24}
            className="shrink-0"
            aria-hidden="true"
          />

          <p className="text-sm leading-6">
            {totalCount === 0 ? (
              "No required keywords were identified for this job."
            ) : (
              <>
                <strong className="font-medium">
                    {matchedCount} out of {totalCount}
                </strong>{" "}
                 required keywords found on your resume.
                {matchedCount < totalCount
                  ? " Review the missing keywords and add relevant experience where accurate."
                  : " Your resume includes all identified keywords."}
              </>
            )}
          </p>
        </div>

        <button
          type="button"
          onClick={onTailor}
          disabled={!onTailor || totalCount === 0}
          className={`mt-4 w-full rounded-full border bg-black px-4 py-2 text-xs font-medium text-white hover:bg-zinc-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed ${isDarkMode
            ? "border-zinc-600 disabled:border-zinc-700 disabled:bg-zinc-800 disabled:text-zinc-400"
            : "border-transparent disabled:bg-zinc-200 disabled:text-zinc-600"}`}
        >
          Tailor my resume
        </button>

      
      </div>
    </section>
  );
}
