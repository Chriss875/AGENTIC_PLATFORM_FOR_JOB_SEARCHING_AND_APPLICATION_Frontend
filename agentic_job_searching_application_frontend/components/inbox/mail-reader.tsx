"use client";

import { Archive, ArchiveRestore, ArrowLeft, ChevronLeft, ChevronRight, MailOpen, Reply, Star } from "lucide-react";
import type { EmailCategory, InboxMessage } from "@/types/inbox-message";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { formatMailDate } from "@/lib/inbox-utils";
import { categoryLabel } from "./mail-categories";
import MailAvatar from "./mail-avatar";
import ReplyComposer from "./reply-composer";

type Props = {
  activeCategory: EmailCategory;
  message: InboxMessage | undefined;
  position: number;
  total: number;
  notice: string;
  composing: boolean;
  draft: string;
  onBack: () => void;
  onNavigate: (direction: -1 | 1) => void;
  onStar: () => void;
  onArchive: () => void;
  onReply: () => void;
  onDraftChange: (value: string) => void;
  onSaveReply: () => void;
  onCancelReply: () => void;
};

export default function MailReader({
  activeCategory, message, position, total, notice, composing, draft, onBack, onNavigate, onStar,
  onArchive, onReply, onDraftChange, onSaveReply, onCancelReply,
}: Props) {
  const isDarkMode = useDashboardTheme();
  const border = isDarkMode ? "border-zinc-800" : "border-zinc-200";
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";
  const iconButton = "flex size-9 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-30";

  if (!message) {
    return (
      <div className={`flex h-full min-h-64 flex-col items-center justify-center gap-3 p-6 ${muted}`}>
        <MailOpen size={36} strokeWidth={1.5} aria-hidden="true" />
        <p className="text-sm">Select a message to read it.</p>
      </div>
    );
  }

  const ArchiveIcon = message.archived ? ArchiveRestore : Archive;

  return (
    <div className={`flex h-full min-h-0 flex-col ${isDarkMode ? "bg-zinc-950" : "bg-zinc-50"}`}>
      <div className={`flex shrink-0 items-center justify-between gap-3 border-b px-4 py-2 ${border}`}>
        <button type="button" onClick={onBack}
          className="flex items-center gap-2 rounded-full px-2 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 lg:hidden">
          <ArrowLeft size={16} aria-hidden="true" /> Messages
        </button>
        <p className={`hidden text-xs lg:block ${muted}`}>{categoryLabel(activeCategory)}</p>
        <div className="ml-auto flex items-center gap-2">
          <span className={`text-xs ${muted}`}>{position + 1} of {total}</span>
          <button type="button" aria-label="Previous message" onClick={() => onNavigate(-1)}
            disabled={position <= 0} className={iconButton}><ChevronLeft size={18} aria-hidden="true" /></button>
          <button type="button" aria-label="Next message" onClick={() => onNavigate(1)}
            disabled={position >= total - 1} className={iconButton}><ChevronRight size={18} aria-hidden="true" /></button>
        </div>
      </div>

      <div className="min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
        <div className="mx-auto max-w-4xl">
          <article aria-labelledby="mail-subject"
            className={`rounded-2xl border p-5 sm:p-7 ${border} ${isDarkMode ? "bg-zinc-900" : "bg-white"}`}>
            <div className="flex items-start gap-3">
              <MailAvatar logo={message.direction === "outgoing" ? null : message.companyLogo} />
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold">{message.senderName}</p>
                <p className={`mt-1 break-all text-xs ${muted}`}>{message.senderEmail}</p>
                <p className={`mt-1 break-all text-xs ${muted}`}>To: {message.recipientEmail}</p>
              </div>
            </div>
            <time dateTime={message.receivedAt} className={`mt-4 block text-xs ${muted}`}>
              {formatMailDate(message.receivedAt, true)}
            </time>
            <h2 id="mail-subject" className="mt-6 break-words text-xl font-semibold leading-7">{message.subject}</h2>
            <div className="mt-6 whitespace-pre-wrap break-words text-sm leading-7">{message.body}</div>
          </article>
          {composing && (
            <ReplyComposer recipient={message.senderEmail} value={draft}
              onChange={onDraftChange} onSave={onSaveReply} onCancel={onCancelReply} />
          )}
        </div>
      </div>

      <div role="group" aria-label="Message actions"
        className={`mx-4 mb-4 flex shrink-0 flex-wrap items-center gap-2 rounded-2xl border p-2 shadow-sm sm:mx-6 ${border} ${isDarkMode ? "bg-zinc-900" : "bg-white"}`}>
        <button type="button" onClick={onReply} disabled={message.direction === "outgoing"}
          className="inline-flex items-center gap-2 rounded-full border border-zinc-500 bg-black px-4 py-2 text-sm text-white focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-40">
          <Reply size={16} aria-hidden="true" /> Reply
        </button>
        <div className="ml-auto flex items-center gap-1">
          <button type="button" onClick={onStar} aria-pressed={message.starred}
            aria-label={message.starred ? "Unstar message" : "Star message"}
            className="inline-flex items-center gap-2 rounded-full px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600">
            <Star size={18} aria-hidden="true" className={message.starred ? "fill-amber-500 text-amber-500" : ""} />
            <span className="hidden sm:inline">{message.starred ? "Starred" : "Star"}</span>
          </button>
          <button type="button" onClick={onArchive} disabled={message.direction === "outgoing"}
            aria-label={message.archived ? "Restore to inbox" : "Archive message"}
            className="inline-flex items-center gap-2 rounded-full px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-blue-600 disabled:cursor-not-allowed disabled:opacity-40">
            <ArchiveIcon size={18} aria-hidden="true" />
            <span className="hidden sm:inline">{message.archived ? "Restore" : "Archive"}</span>
          </button>
        </div>
        {notice && <p role="status" className={`w-full px-2 pb-1 text-xs lg:hidden ${muted}`}>{notice}</p>}
      </div>
    </div>
  );
}
