import InboxWorkspace from "@/components/inbox/inbox-workspace";
import { demoInboxMessages } from "@/lib/demo-inbox-messages";

export default function InboxPage() {
  return <InboxWorkspace initialMessages={demoInboxMessages} />;
}
