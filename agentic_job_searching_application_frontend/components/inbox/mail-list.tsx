"use client";

import { Star } from "lucide-react";
import type { InboxMessage } from "@/types/inbox-message";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { formatMailDate } from "@/lib/inbox-utils";
import MailAvatar from "./mail-avatar";
import { categoryLabel } from "./mail-categories";

type Props = {
  messages: InboxMessage[];
  selectedId: string | null;
  onSelect: (id: string) => void;
};

export default function MailList({ messages, selectedId, onSelect }: Props) {
  const isDarkMode = useDashboardTheme();
  const border = isDarkMode ? "border-zinc-800" : "border-zinc-200";
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";

  if (messages.length === 0) {
    return <p className={`rounded-2xl border p-6 text-center text-sm ${border} ${muted}`}>No messages in this view.</p>;
  }

  return (
    <ul aria-label="Messages" className={`overflow-hidden rounded-2xl border ${border}`}>
      {messages.map((message) => (
        <li key={message.id} className={`border-b last:border-b-0 ${border}`}>
          <button type="button" aria-label={`Open ${message.subject}`}
            aria-pressed={selectedId === message.id}
            onClick={() => onSelect(message.id)}
            className={`block min-h-36 w-full border-l-4 p-4 text-left focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-blue-600 ${
              selectedId === message.id
                ? `border-l-[#28EC5C] ${isDarkMode ? "bg-zinc-800" : "bg-zinc-100"}`
                : `border-l-transparent ${isDarkMode ? "hover:bg-zinc-900" : "hover:bg-zinc-50"}`
            }`}>
            <span className="flex items-start gap-3">
              <MailAvatar logo={message.companyLogo} />
              <span className="min-w-0 flex-1">
                <span className="flex items-start justify-between gap-2">
                  <span className={`min-w-0 truncate text-sm ${!message.isRead ? "font-semibold" : "font-medium"}`}>
                    {message.direction === "outgoing" ? `To: ${message.recipientEmail}` : message.senderName}
                  </span>
                  {message.starred && <Star size={14} fill="currentColor" className="shrink-0 text-amber-500" aria-label="Starred" />}
                </span>
                <span className={`mt-1 block truncate text-xs ${muted}`}>{message.company}</span>
              </span>
            </span>
            <span className="mt-3 flex items-center justify-between gap-2">
              <span className={`rounded border px-2 py-0.5 text-xs font-semibold uppercase tracking-wide ${isDarkMode ? "border-zinc-600 bg-zinc-700 text-white" : "border-zinc-300 bg-zinc-100 text-zinc-900"}`}>
                {categoryLabel(message.category)}
              </span>
              <time dateTime={message.receivedAt} className={`shrink-0 text-xs ${muted}`}>
                {formatMailDate(message.receivedAt)}
              </time>
            </span>
            <span className={`mt-2 block truncate text-sm ${!message.isRead ? "font-semibold" : "font-medium"}`}>{message.subject}</span>
            <span className={`mt-1 line-clamp-2 text-sm leading-5 ${muted}`}>{message.body.replace(/\s+/g, " ")}</span>
            {!message.isRead && <span className="sr-only">Unread</span>}
          </button>
        </li>
      ))}
    </ul>
  );
}
