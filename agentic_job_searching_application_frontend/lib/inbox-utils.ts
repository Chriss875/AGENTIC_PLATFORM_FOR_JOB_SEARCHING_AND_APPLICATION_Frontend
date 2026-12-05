import type { EmailCategory, InboxMessage, MailFolder } from "@/types/inbox-message";

export function filterInboxMessages(
  messages: InboxMessage[],
  folder: MailFolder,
  category: EmailCategory,
  query: string,
) {
  const search = query.trim().toLowerCase();
  return messages.filter((message) => {
    const inFolder = folder === "starred" ? message.starred
      : folder === "archived" ? message.archived && message.direction === "incoming"
      : folder === "sent" ? message.direction === "outgoing"
      : message.direction === "incoming" && !message.archived;
    const matchesCategory = category === "primary" || message.category === category;
    const text = [message.senderName, message.senderEmail, message.recipientEmail,
      message.company, message.subject, message.body].join(" ").toLowerCase();
    return inFolder && matchesCategory && text.includes(search);
  }).sort((first, second) => Date.parse(second.receivedAt) - Date.parse(first.receivedAt));
}

export function formatMailDate(date: string, full = false) {
  return new Intl.DateTimeFormat("en-GB", {
    day: "numeric", month: "short", ...(full ? { year: "numeric", hour: "2-digit", minute: "2-digit" } as const : {}),
    timeZone: "Africa/Dar_es_Salaam",
  }).format(new Date(date));
}

export function replySubject(subject: string) {
  return /^re:/i.test(subject) ? subject : `Re: ${subject}`;
}
