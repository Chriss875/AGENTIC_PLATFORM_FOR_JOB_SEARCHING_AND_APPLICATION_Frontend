"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Menu } from "@base-ui/react/menu";
import { Dialog } from "@base-ui/react/dialog";
import { BookOpen, ChevronsUpDown, CreditCard, LogOut, Settings, UserRound } from "lucide-react";
import { loadProfile, subscribeToProfileChanges } from "@/lib/profile-storage";
import { signOutOfApp } from "@/lib/auth-actions";
import type { Account } from "@/types/account";

export default function SidebarProfile({ isCollapsed, isDarkMode, account }: { isCollapsed: boolean; isDarkMode: boolean; account: Account }) {
  const [identity, setIdentity] = useState({ name: "", email: "" });
  const [help, setHelp] = useState<"billing" | "guide" | null>(null);
  const router = useRouter();
  const itemStyle = `flex cursor-pointer items-center gap-3 rounded-xl px-3 py-3 text-sm outline-none ${isDarkMode ? "data-[highlighted]:bg-zinc-800" : "data-[highlighted]:bg-zinc-100"}`;
  const helpContent = {
    billing: { title: "Billing", description: "Billing is not connected yet. Plan and payment details will be available here once billing is set up." },
    guide: { title: "How it works", description: "Browse New jobs, set your Job Preferences, and organize applications in Tracked jobs. Use Actions to review application questions, Documents to manage your files, and Inbox to view messages. Profile holds your professional and personal information. You are signed in with Google; your profile and job preferences are saved to the server." },
  };

  useEffect(() => {
    let active = true;
    function refresh() {
      loadProfile().then(({ profile, summary }) => {
        if (active) setIdentity({ name: summary.fullName, email: profile.email });
      }).catch(() => {
        if (active) setIdentity({ name: "", email: "" });
      });
    }
    const unsubscribe = subscribeToProfileChanges(refresh);
    refresh();
    return () => { active = false; unsubscribe(); };
  }, []);

  // Prefer what the person typed on their profile; fall back to their Google account.
  const name = identity.name || account.name;
  const email = identity.email || account.email;

  return <>
    <Menu.Root modal={false}>
    <Menu.Trigger aria-label="Profile menu"
    title={isCollapsed ? name || "Your profile" : undefined}
    className={`mt-4 flex shrink-0 items-center rounded-xl py-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600 ${isCollapsed ? "justify-center" : "gap-3 px-2"} ${isDarkMode ? "hover:bg-zinc-800" : "hover:bg-zinc-100"}`}>
    <span className={`flex size-9 shrink-0 items-center justify-center rounded-full ${isDarkMode ? "bg-zinc-800 text-white" : "bg-zinc-100 text-zinc-900"}`}>
      {account.image
        // eslint-disable-next-line @next/next/no-img-element -- a small avatar from Google; no image optimizer needed
        ? <img src={account.image} alt="" referrerPolicy="no-referrer" className="size-9 rounded-full object-cover" />
        : <UserRound size={21} aria-hidden="true" />}
    </span>
    {!isCollapsed && <span className="min-w-0 flex-1">
      <span title={name || undefined} className="block truncate text-sm font-medium">{name || "Your profile"}</span>
      <span title={email || undefined} className={`mt-0.5 block truncate text-xs ${isDarkMode ? "text-zinc-300" : "text-zinc-600"}`}>{email || "Add your details"}</span>
    </span>}
    {!isCollapsed && <ChevronsUpDown size={16} className="shrink-0" aria-hidden="true" />}
    </Menu.Trigger>
    <Menu.Portal>
      <Menu.Positioner side="top" align="start" sideOffset={8} className="z-50">
        <Menu.Popup data-dashboard className={`w-64 max-w-[calc(100vw_-_24px)] rounded-2xl border p-2 shadow-lg ${isDarkMode ? "border-zinc-700 bg-zinc-900 text-white" : "border-zinc-200 bg-white text-zinc-900"}`}>
          <p className={`px-3 pt-2 pb-1 text-xs ${isDarkMode ? "text-zinc-400" : "text-zinc-500"}`}>Help</p>
          <Menu.Item onClick={() => setHelp("guide")} className={itemStyle}><BookOpen size={18} aria-hidden="true" />How it works</Menu.Item>
          <Menu.Separator className={`my-2 border-t ${isDarkMode ? "border-zinc-700" : "border-zinc-200"}`} />
          <Menu.Item onClick={() => router.push("/profile")} className={itemStyle}><Settings size={18} aria-hidden="true" />Settings</Menu.Item>
          <Menu.Item onClick={() => setHelp("billing")} className={itemStyle}><CreditCard size={18} aria-hidden="true" />Billing</Menu.Item>
          <Menu.Item onClick={() => { void signOutOfApp(); }} className={itemStyle}><LogOut size={18} aria-hidden="true" />Sign out</Menu.Item>
        </Menu.Popup>
      </Menu.Positioner>
    </Menu.Portal>
    </Menu.Root>
    <Dialog.Root open={help !== null} onOpenChange={(open) => { if (!open) setHelp(null); }}>
      <Dialog.Portal>
        <Dialog.Backdrop className="fixed inset-0 z-50 bg-black/40" />
        <Dialog.Popup data-dashboard className={`fixed top-1/2 left-1/2 z-50 w-[calc(100vw_-_32px)] max-w-md -translate-x-1/2 -translate-y-1/2 rounded-2xl border p-6 shadow-xl ${isDarkMode ? "border-zinc-700 bg-zinc-900 text-white" : "border-zinc-200 bg-white text-zinc-900"}`}>
          <Dialog.Title className="text-lg font-semibold">{help ? helpContent[help].title : ""}</Dialog.Title>
          <Dialog.Description className={`mt-3 text-sm leading-6 ${isDarkMode ? "text-zinc-300" : "text-zinc-600"}`}>{help ? helpContent[help].description : ""}</Dialog.Description>
          <div className="mt-5 flex justify-end"><Dialog.Close className="rounded-xl border border-zinc-500 bg-black px-4 py-2 text-sm font-medium text-white focus-visible:outline-2 focus-visible:outline-blue-600">Close</Dialog.Close></div>
        </Dialog.Popup>
      </Dialog.Portal>
    </Dialog.Root>
  </>;
}
