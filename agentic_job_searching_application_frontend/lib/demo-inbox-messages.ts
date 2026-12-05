import type { InboxMessage } from "@/types/inbox-message";

export const demoMailbox = "you@example.com";

// Fictional messages for frontend practice. These are not fetched from Gmail.
const base = {
  recipientEmail: demoMailbox,
  direction: "incoming",
  isRead: false,
  starred: false,
  archived: false,
} as const;

export const demoInboxMessages: InboxMessage[] = [
  {
    ...base, id: "mail-confirmation", threadId: "thread-nmb",
    senderName: "NMB Hiring Team", senderEmail: "careers@nmb.example",
    company: "NMB Bank", companyLogo: "/companies/NMB logo.png",
    subject: "We received your application",
    body: "Hello Christopher,\n\nThank you for applying for the Principal Software Engineer position. We have received your application and our recruitment team will review it.\n\nWe will contact you if your experience matches the next stage of the process.\n\nKind regards,\nNMB Hiring Team\n\nThis is a fictional practice email.",
    receivedAt: "2026-12-04T17:00:00Z", category: "confirmation",
  },
  {
    ...base, id: "mail-interview", threadId: "thread-example",
    senderName: "Example Technology Recruitment", senderEmail: "recruitment@technology.example",
    company: "Example Technology", companyLogo: null,
    subject: "Interview invitation — Backend Software Engineer",
    body: "Hello Christopher,\n\nWe enjoyed reviewing your application and would like to invite you to an interview for the Backend Software Engineer role.\n\nPlease reply with your availability for next week. The conversation will cover your API development experience and how you approach testing.\n\nBest regards,\nExample Technology Recruitment\n\nThis is a fictional practice email.",
    receivedAt: "2026-12-04T12:30:00Z", category: "interview", starred: true,
  },
  {
    ...base, id: "mail-verification", threadId: "thread-verification",
    senderName: "NMB Recruitment", senderEmail: "verification@nmb.example",
    company: "NMB Bank", companyLogo: "/companies/NMB logo.png",
    subject: "Verify the details on your application",
    body: "Hello Christopher,\n\nPlease review the contact details on your application and confirm that your email address and telephone number are up to date.\n\nThere is no verification link in this practice message.\n\nNMB Recruitment",
    receivedAt: "2026-12-03T09:00:00Z", category: "verification", isRead: true,
  },
  {
    ...base, id: "mail-offer", threadId: "thread-offer",
    senderName: "NMB Hiring Team", senderEmail: "careers@nmb.example",
    company: "NMB Bank", companyLogo: "/companies/NMB logo.png",
    subject: "Your application has reached the offer stage",
    body: "Hello Christopher,\n\nWe are pleased to let you know that your application has reached the offer stage. A recruiter will explain the terms and next steps.\n\nThis message is only demo content and does not represent a real job offer.\n\nKind regards,\nNMB Hiring Team",
    receivedAt: "2026-12-02T10:00:00Z", category: "offer", isRead: true,
  },
  {
    ...base, id: "mail-reminder", threadId: "thread-example",
    senderName: "Example Technology Recruitment", senderEmail: "recruitment@technology.example",
    company: "Example Technology", companyLogo: null,
    subject: "Reminder: confirm your interview availability",
    body: "Hello Christopher,\n\nA quick reminder to confirm your availability for your upcoming interview. Please reply when you have a suitable time.\n\nThank you,\nExample Technology Recruitment",
    receivedAt: "2026-12-01T13:00:00Z", category: "reminder", isRead: true,
  },
  {
    ...base, id: "mail-onboarding", threadId: "thread-onboarding",
    senderName: "NMB People Team", senderEmail: "people@nmb.example",
    company: "NMB Bank", companyLogo: "/companies/NMB logo.png",
    subject: "Your onboarding checklist",
    body: "Hello Christopher,\n\nThis sample checklist shows how an onboarding message will appear. Your recruiter would normally provide the documents and steps needed before your first day.\n\nNo action is required for this fictional message.\n\nNMB People Team",
    receivedAt: "2026-11-30T08:00:00Z", category: "onboarding", isRead: true,
  },
  {
    ...base, id: "mail-rejection", threadId: "thread-other-role",
    senderName: "Example Technology Recruitment", senderEmail: "recruitment@technology.example",
    company: "Example Technology", companyLogo: null,
    subject: "Update on your Data Engineer application",
    body: "Hello Christopher,\n\nThank you for your interest in the Data Engineer position. We have decided to proceed with another candidate for this particular role.\n\nWe appreciate your time and encourage you to consider future opportunities.\n\nExample Technology Recruitment\n\nThis is a fictional practice email.",
    receivedAt: "2026-11-29T10:00:00Z", category: "rejection", isRead: true,
  },
  {
    ...base, id: "mail-archived", threadId: "thread-old",
    senderName: "NMB Hiring Team", senderEmail: "careers@nmb.example",
    company: "NMB Bank", companyLogo: "/companies/NMB logo.png",
    subject: "Earlier application update",
    body: "Hello Christopher,\n\nThis is a sample archived application update. You can restore it to the inbox using the button below.\n\nNMB Hiring Team",
    receivedAt: "2026-11-27T09:00:00Z", category: "confirmation", archived: true, isRead: true,
  },
  {
    ...base, id: "mail-sent", threadId: "thread-example",
    senderName: "You", senderEmail: demoMailbox,
    company: "Example Technology", companyLogo: null,
    recipientEmail: "recruitment@technology.example",
    subject: "Re: Interview invitation — Backend Software Engineer",
    body: "Thank you for the invitation. I am available next week and look forward to discussing the role.\n\nThis is a sample sent reply, not an email sent through Gmail.",
    receivedAt: "2026-11-28T14:00:00Z", category: "interview", direction: "outgoing", isRead: true,
  },
];
