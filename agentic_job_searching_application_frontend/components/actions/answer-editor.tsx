"use client";
import { useId, useState } from "react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";

type AnswerEditorProps = {
  answer: string;
  isSubmitted: boolean;
  onAnswerChange: (value: string) => void;
};

export default function AnswerEditor({
  answer,
  isSubmitted,
  onAnswerChange,
}: AnswerEditorProps) {
  const isDarkMode = useDashboardTheme();
  const [mode, setMode] = useState<"assisted" | "manual">("manual");
  const answerId = useId();
  const countId = `${answerId}-count`;

  return (
    <div className="space-y-4">
      <div
        role="group"
        aria-label="Answer preparation mode"
        className={`grid grid-cols-2 rounded-full p-1 ${
          isDarkMode ? "bg-zinc-800" : "bg-zinc-100"
        }`}
      >
        <button
          type="button"
          aria-pressed={mode === "assisted"}
          disabled={isSubmitted}
          onClick={() => setMode("assisted")}
          className={`rounded-full px-4 py-2 text-xs font-medium focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed ${
            mode === "assisted"
              ? "bg-white text-black shadow-sm"
              : ""
          }`}
        >
          AI-assisted
        </button>

        <button
          type="button"
          aria-pressed={mode === "manual"}
          disabled={isSubmitted}
          onClick={() => setMode("manual")}
          className={`rounded-full px-4 py-2 text-xs font-medium focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed ${
            mode === "manual"
              ? "bg-white text-black shadow-sm"
              : ""
          }`}
        >
          Write my own
        </button>
      </div>

      {mode === "assisted" && (
        <p className="text-xs leading-5 text-zinc-500">
          Assisted drafting is not available yet. You can still write or
          edit your answer below.
        </p>
      )}

      <div
        className={`rounded-2xl border p-4 focus-within:ring-1 focus-within:ring-zinc-400 ${
          isDarkMode
            ? "border-zinc-700 bg-zinc-900"
            : "border-zinc-200 bg-white"
        }`}
      >
        <div className="flex items-center justify-between gap-3">
          <label htmlFor={answerId} className="text-xs text-zinc-500">
            Your answer
          </label>
          <span id={countId} className="text-xs text-zinc-500">
            {answer.length} characters
          </span>
        </div>

        <textarea
          id={answerId}
          aria-describedby={countId}
          value={answer}
          readOnly={isSubmitted}
          onChange={(event) => onAnswerChange(event.target.value)}
          placeholder="Enter your response"
          rows={4}
          className="mt-2 block min-h-24 w-full resize-y bg-transparent text-sm leading-6 text-inherit outline-none placeholder:text-zinc-400"
        />
      </div>

      {isSubmitted && (
        <p className="text-xs text-zinc-500">
          This answer has been submitted in the demo and is read-only.
        </p>
      )}
    </div>
  );
}
