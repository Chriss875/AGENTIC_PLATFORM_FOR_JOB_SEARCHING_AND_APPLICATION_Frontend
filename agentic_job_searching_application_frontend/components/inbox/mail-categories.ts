import {
  BadgeCheck, Bell, CircleX, Inbox, MessagesSquare, PartyPopper, ShieldCheck,
} from "lucide-react";
import type { EmailCategory } from "@/types/inbox-message";

export const mailCategories = [
  { id: "primary", label: "Primary", Icon: Inbox },
  { id: "verification", label: "Verification", Icon: ShieldCheck },
  { id: "interview", label: "Interview", Icon: MessagesSquare },
  { id: "offer", label: "Offer", Icon: BadgeCheck },
  { id: "rejection", label: "Rejection", Icon: CircleX },
  { id: "confirmation", label: "Confirmation", Icon: BadgeCheck },
  { id: "onboarding", label: "Onboarding", Icon: PartyPopper },
  { id: "reminder", label: "Reminder", Icon: Bell },
] satisfies { id: EmailCategory; label: string; Icon: typeof Inbox }[];

export function categoryLabel(category: EmailCategory) {
  return mailCategories.find((item) => item.id === category)?.label ?? category;
}
