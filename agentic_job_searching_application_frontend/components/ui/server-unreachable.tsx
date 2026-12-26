"use client";

import { useEffect, useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { ServerUnreachableError } from "@/lib/api-client";

const AUTO_RETRY_SECONDS = 15;

/** Laptop → broken cable → server, with packets fizzling out at the gap. */
function OfflineIllustration({ dark }: { dark: boolean }) {
  const line = dark ? "text-zinc-500" : "text-zinc-400";
  const fill = dark ? "fill-zinc-900" : "fill-white";
  return (
    <svg viewBox="0 0 240 120" className={`offline-float h-auto w-56 ${line}`} aria-hidden="true">
      {/* laptop */}
      <rect x="22" y="36" width="58" height="38" rx="4" className={fill} stroke="currentColor" strokeWidth="2.5" />
      <rect x="29" y="43" width="44" height="24" rx="2" className={dark ? "fill-zinc-800" : "fill-zinc-100"} />
      <path d="M14 80h74l-6 6H20z" className={fill} stroke="currentColor" strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M44 53q7 -6 14 0" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
      <circle cx="51" cy="58" r="1.8" fill="currentColor" />

      {/* cable with a gap in the middle */}
      <path d="M88 64h24" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeDasharray="1 5" />
      <path d="M128 64h24" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeDasharray="1 5" />
      {[0, 0.73, 1.46].map((delay) => (
        <circle key={delay} cx="92" cy="64" r="3" className="offline-packet fill-blue-500" style={{ animationDelay: `${delay}s` }} />
      ))}
      <g className="offline-spark text-amber-500">
        <path d="M120 52l-4 10h6l-4 10" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      </g>

      {/* server rack */}
      <g>
        {[30, 54, 78].map((y, index) => (
          <g key={y}>
            <rect x="156" y={y} width="62" height="20" rx="4" className={fill} stroke="currentColor" strokeWidth="2.5" />
            <path d={`M166 ${y + 10}h22`} stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            <circle cx="206" cy={y + 10} r="3.2" className="offline-blink fill-red-500" style={{ animationDelay: `${index * 0.25}s` }} />
          </g>
        ))}
      </g>
    </svg>
  );
}

/**
 * Full-panel message for when a page could not load its data from the backend.
 * When the server is unreachable it retries on its own (on a countdown and as soon
 * as the browser comes back online); other failures wait for the user.
 */
export default function ServerUnreachable({ what, error, onRetry, isDarkMode }: {
  /** What failed to load, e.g. "profile" or "job preferences". */
  what: string;
  error: unknown;
  onRetry: () => void;
  isDarkMode: boolean;
}) {
  const unreachable = error instanceof ServerUnreachableError;
  const [secondsLeft, setSecondsLeft] = useState(AUTO_RETRY_SECONDS);

  useEffect(() => {
    if (!unreachable) return;
    const timer = window.setInterval(() => {
      setSecondsLeft((seconds) => Math.max(seconds - 1, 0));
    }, 1000);
    window.addEventListener("online", onRetry);
    return () => { window.clearInterval(timer); window.removeEventListener("online", onRetry); };
  }, [unreachable, onRetry]);

  // Retry outside the state update: calling it inside would update the parent mid-render.
  useEffect(() => {
    if (unreachable && secondsLeft === 0) onRetry();
  }, [unreachable, secondsLeft, onRetry]);

  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-600";
  const title = unreachable ? "We can’t reach the server right now" : `Something went wrong loading your ${what}`;
  const detail = unreachable
    ? "Your connection or our server seems to be taking a break. We’ll keep trying in the background."
    : `The server answered with an error${error instanceof Error && error.message ? ` (“${error.message}”)` : ""}. Please try again in a moment.`;
  const progress = 1 - secondsLeft / AUTO_RETRY_SECONDS;

  return (
    <div role="alert" className="flex min-h-[60vh] w-full items-center justify-center p-6">
      <div className={`flex w-full max-w-md flex-col items-center rounded-3xl border px-6 py-10 text-center sm:px-10 ${isDarkMode ? "border-zinc-800 bg-zinc-900/60" : "border-zinc-200 bg-white"}`}>
        <OfflineIllustration dark={isDarkMode} />
        <h2 className="mt-6 text-lg font-semibold">{title}</h2>
        <p className={`mt-2 text-sm leading-6 ${muted}`}>{detail}</p>

        <p className={`mt-4 inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium ${isDarkMode ? "bg-emerald-950/60 text-emerald-300" : "bg-emerald-50 text-emerald-700"}`}>
          <ShieldCheck size={14} aria-hidden="true" />
          Your saved {what} {what.endsWith("s") ? "are" : "is"} safe
        </p>

        <button type="button" onClick={onRetry}
          className={`mt-7 inline-flex h-11 items-center justify-center gap-2 rounded-xl px-5 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${isDarkMode ? "bg-white text-zinc-950" : "bg-zinc-950 text-white"}`}>
          <RefreshCw size={16} aria-hidden="true" />
          Try again now
        </button>

        {unreachable && (
          <div className={`mt-4 w-full max-w-56 text-xs ${muted}`} aria-live="polite">
            <div className={`h-1 overflow-hidden rounded-full ${isDarkMode ? "bg-zinc-800" : "bg-zinc-100"}`}>
              <div className="h-full rounded-full bg-blue-500 transition-[width] duration-1000 ease-linear" style={{ width: `${progress * 100}%` }} />
            </div>
            <p className="mt-2">Retrying automatically in {secondsLeft}s</p>
          </div>
        )}

      </div>
    </div>
  );
}
