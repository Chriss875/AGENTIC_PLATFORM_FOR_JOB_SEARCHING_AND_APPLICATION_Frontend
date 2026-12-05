"use client";

import { useEffect, useRef, type FormEvent } from "react";
import { Send } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";

type Props = {
  recipient: string;
  value: string;
  onChange: (value: string) => void;
  onSave: () => void;
  onCancel: () => void;
};

export default function ReplyComposer({ recipient, value, onChange, onSave, onCancel }: Props) {
  const isDarkMode = useDashboardTheme();
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  useEffect(() => { textareaRef.current?.focus(); }, []);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (value.trim()) onSave();
  }

  return (
    <form onSubmit={submit} className={`mt-6 rounded-2xl border p-4 ${isDarkMode ? "border-zinc-700 bg-zinc-900" : "border-zinc-200 bg-white"}`}>
      <p className={`break-all text-xs ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>To: {recipient}</p>
      <label htmlFor="mail-reply" className="mt-4 block text-sm font-medium">Your reply</label>
      <textarea ref={textareaRef} id="mail-reply" value={value} maxLength={10000}
        onChange={(event) => onChange(event.target.value)} required rows={5}
        placeholder="Write your reply…"
        className={`mt-2 block min-h-32 w-full resize-y rounded-xl border bg-transparent p-3 text-sm leading-6 focus-visible:outline-2 focus-visible:outline-blue-600 ${isDarkMode ? "border-zinc-700 placeholder:text-zinc-500" : "border-zinc-300 placeholder:text-zinc-400"}`} />
      <p className={`mt-2 text-xs ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>
        This demo saves your reply to Sent. It does not send an email through Gmail.
      </p>
      <div className="mt-4 flex flex-wrap gap-3">
        <button type="submit" disabled={!value.trim()}
          className="inline-flex items-center gap-2 rounded-full border border-zinc-500 bg-black px-4 py-2 text-sm text-white focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-40">
          <Send size={16} aria-hidden="true" /> Save demo reply
        </button>
        <button type="button" onClick={onCancel}
          className="rounded-full border border-zinc-400 px-4 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600">Cancel</button>
      </div>
    </form>
  );
}
