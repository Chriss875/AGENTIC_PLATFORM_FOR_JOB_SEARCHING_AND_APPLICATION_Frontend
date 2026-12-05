"use client";

import { useState } from "react";
import { Menu } from "@base-ui/react/menu";
import { Archive, Ellipsis, Inbox, RotateCw, Search, Send, Star } from "lucide-react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import type { EmailCategory, InboxMessage, MailFolder } from "@/types/inbox-message";
import { demoMailbox } from "@/lib/demo-inbox-messages";
import { filterInboxMessages, replySubject } from "@/lib/inbox-utils";
import { mailCategories } from "./mail-categories";
import MailList from "./mail-list";
import MailReader from "./mail-reader";

const folderOptions = [
  { id: "starred", label: "Starred", Icon: Star },
  { id: "archived", label: "Archived", Icon: Archive },
  { id: "sent", label: "Sent", Icon: Send },
] as const;

export default function InboxWorkspace({ initialMessages }: { initialMessages: InboxMessage[] }) {
  const isDarkMode = useDashboardTheme();
  const [messages, setMessages] = useState(initialMessages);
  const [folder, setFolder] = useState<MailFolder>("inbox");
  const [category, setCategory] = useState<EmailCategory>("primary");
  const [query, setQuery] = useState("");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [replyOpenId, setReplyOpenId] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState("");
  const visibleMessages = filterInboxMessages(messages, folder, category, query);
  const selectedMessage = visibleMessages.find((message) => message.id === selectedId);
  const position = visibleMessages.findIndex((message) => message.id === selectedId);
  const border = isDarkMode ? "border-zinc-800" : "border-zinc-200";
  const muted = isDarkMode ? "text-zinc-400" : "text-zinc-500";
  const folderLabel = folderOptions.find((item) => item.id === folder)?.label ?? "Inbox";
  const iconButton = `flex size-9 items-center justify-center rounded-full focus-visible:outline-2 focus-visible:outline-blue-600 ${isDarkMode ? "bg-zinc-800" : "bg-zinc-100"}`;

  function selectMessage(id: string) {
    setSelectedId(id);
    setMessages((previous) => previous.map((message) =>
      message.id === id ? { ...message, isRead: true } : message,
    ));
    setNotice("");
  }

  function changeFolder(nextFolder: MailFolder) {
    setFolder(nextFolder);
    setCategory("primary");
    setQuery("");
    setSelectedId(null);
    setNotice("");
  }

  function toggleStar() {
    if (!selectedMessage) return;
    setMessages((previous) => previous.map((message) =>
      message.id === selectedMessage.id ? { ...message, starred: !message.starred } : message,
    ));
    setNotice(selectedMessage.starred ? "Star removed in this demo." : "Message starred in this demo.");
  }

  function toggleArchive() {
    if (!selectedMessage || selectedMessage.direction === "outgoing") return;
    setMessages((previous) => previous.map((message) =>
      message.id === selectedMessage.id ? { ...message, archived: !message.archived } : message,
    ));
    if (folder === "inbox" || folder === "archived") {
      const next = visibleMessages[position + 1] ?? visibleMessages[position - 1];
      if (next) selectMessage(next.id);
      else setSelectedId(null);
    }
    setNotice(selectedMessage.archived ? "Message restored to the demo inbox." : "Message archived in this demo.");
  }

  function saveDemoReply() {
    if (!selectedMessage || selectedMessage.direction === "outgoing") return;
    const body = (drafts[selectedMessage.id] ?? "").trim();
    if (!body) return;
    const reply: InboxMessage = {
      ...selectedMessage,
      id: crypto.randomUUID(),
      senderName: "You",
      senderEmail: demoMailbox,
      recipientEmail: selectedMessage.senderEmail,
      subject: replySubject(selectedMessage.subject),
      body,
      direction: "outgoing",
      receivedAt: new Date().toISOString(),
      isRead: true,
      starred: false,
      archived: false,
    };
    setMessages((previous) => [reply, ...previous]);
    setDrafts((previous) => ({ ...previous, [selectedMessage.id]: "" }));
    setReplyOpenId(null);
    setNotice("Reply saved to demo Sent. Nothing was sent through Gmail.");
  }

  return (
    <div className="grid h-full min-h-0 min-w-0 lg:grid-cols-[minmax(360px,440px)_minmax(0,1fr)]">
      <section aria-labelledby="mail-list-heading"
        className={`min-h-0 min-w-0 flex-col border-r ${border} ${selectedMessage ? "hidden lg:flex" : "flex"}`}>
        <div className="shrink-0 p-4 pb-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex min-w-0 items-baseline gap-2">
              <h2 id="mail-list-heading" className="text-2xl font-medium">Mail</h2>
              {folder !== "inbox" && <span className={`text-xs ${muted}`}>{folderLabel}</span>}
            </div>
            <div className="flex items-center gap-2">
              {folder !== "inbox" && (
                <button type="button" aria-label="Back to inbox" onClick={() => changeFolder("inbox")} className={iconButton}>
                  <Inbox size={16} aria-hidden="true" />
                </button>
              )}
              <button type="button" aria-label="Refresh demo inbox"
                onClick={() => setNotice("Demo inbox is up to date. Gmail sync is not connected yet.")}
                className={iconButton}><RotateCw size={16} aria-hidden="true" /></button>
              <Menu.Root modal={false}>
                <Menu.Trigger aria-label="Mail folders" className={iconButton}><Ellipsis size={18} aria-hidden="true" /></Menu.Trigger>
                <Menu.Portal>
                  <Menu.Positioner align="end" sideOffset={6} className="z-50">
                    <Menu.Popup data-dashboard
                      className={`min-w-44 rounded-2xl border p-2 shadow-lg ${border} ${isDarkMode ? "bg-zinc-900 text-white" : "bg-white text-black"}`}>
                      {folderOptions.map(({ id, label, Icon }) => (
                        <Menu.Item key={id} onClick={() => changeFolder(id)}
                          className={`flex cursor-pointer items-center gap-3 rounded-xl px-3 py-2.5 text-sm outline-none ${isDarkMode ? "data-[highlighted]:bg-zinc-800" : "data-[highlighted]:bg-zinc-100"}`}>
                          <Icon size={18} aria-hidden="true" /> {label}
                        </Menu.Item>
                      ))}
                    </Menu.Popup>
                  </Menu.Positioner>
                </Menu.Portal>
              </Menu.Root>
            </div>
          </div>
          <div className={`mt-4 flex items-center gap-2 rounded-full border px-4 focus-within:ring-1 focus-within:ring-zinc-400 ${isDarkMode ? "border-zinc-700 bg-zinc-900" : "border-zinc-300 bg-white"}`}>
            <Search size={17} className={muted} aria-hidden="true" />
            <input type="search" aria-label="Search emails" placeholder="Search emails" value={query}
              onChange={(event) => setQuery(event.target.value)}
              className="min-w-0 flex-1 bg-transparent py-3 text-sm outline-none" />
          </div>
          <div role="group" aria-label="Email categories" className="mt-3 flex flex-wrap gap-2">
            {mailCategories.map(({ id, label, Icon }) => (
              <button key={id} type="button" aria-pressed={category === id} onClick={() => { setCategory(id); setSelectedId(null); }}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-1 text-xs focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${category === id
                  ? isDarkMode ? "border-zinc-400 bg-zinc-800" : "border-zinc-500 bg-zinc-100"
                  : border}`}>
                <Icon size={14} aria-hidden="true" /> {label}
              </button>
            ))}
          </div>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-4">
          <MailList messages={visibleMessages} selectedId={selectedMessage?.id ?? null} onSelect={selectMessage} />
        </div>
        <div className={`shrink-0 border-t px-4 py-3 text-xs ${border} ${muted}`}>
          <p>Demo mail · Gmail is not connected.</p>
          <p role="status" className={notice ? "mt-2 leading-5" : ""}>{notice}</p>
        </div>
      </section>

      <section aria-label="Email reader" className={`min-h-0 min-w-0 ${selectedMessage ? "block" : "hidden lg:block"}`}>
        <MailReader
          key={selectedMessage?.id ?? "empty-reader"}
          activeCategory={category}
          message={selectedMessage} position={position} total={visibleMessages.length}
          notice={notice}
          composing={Boolean(selectedMessage && replyOpenId === selectedMessage.id)}
          draft={selectedMessage ? drafts[selectedMessage.id] ?? "" : ""}
          onBack={() => setSelectedId(null)}
          onNavigate={(direction) => {
            const next = visibleMessages[position + direction];
            if (next) selectMessage(next.id);
          }}
          onStar={toggleStar}
          onArchive={toggleArchive}
          onReply={() => { if (selectedMessage) setReplyOpenId(selectedMessage.id); }}
          onDraftChange={(value) => {
            if (selectedMessage) setDrafts((previous) => ({ ...previous, [selectedMessage.id]: value }));
          }}
          onSaveReply={saveDemoReply}
          onCancelReply={() => { setReplyOpenId(null); setNotice("Your draft is kept while this page is open."); }}
        />
      </section>
    </div>
  );
}
