export type EmailCategory =
  | "verification" | "interview" | "offer" | "rejection"
  | "confirmation" | "onboarding" | "reminder" | "primary";

export type MailFolder = "inbox" | "starred" | "archived" | "sent";

export type InboxMessage = {
  id: string;
  threadId: string;
  senderName: string;
  senderEmail: string;
  company: string;
  companyLogo: string | null;
  recipientEmail: string;
  subject: string;
  body: string;
  receivedAt: string;
  category: EmailCategory;
  direction: "incoming" | "outgoing";
  isRead: boolean;
  starred: boolean;
  archived: boolean;
};
