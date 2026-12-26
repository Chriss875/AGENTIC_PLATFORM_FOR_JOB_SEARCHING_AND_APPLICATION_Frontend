"use client";
import { useRouter } from "next/navigation";
import { useDashboardPathname } from "@/hooks/use-dashboard-pathname";
import SidebarProfile from "./sidebar-profile";
import type { Account } from "@/types/account";
import { 
  Bookmark, 
  BriefcaseBusiness, 
  FileText, 
  Inbox, 
  ListChecks, 
  SlidersHorizontal, 
  UserRound } from "lucide-react";

const navigationItems = [
  { id: "new-jobs", label: "New jobs", icon: BriefcaseBusiness },
  { id: "actions", label: "Actions", icon: ListChecks },
  { id: "preferences", label: "Job Preferences Settings", icon: SlidersHorizontal },
  { id: "tracked-jobs", label: "Tracked jobs", icon: Bookmark },
  { id: "documents", label: "Documents", icon: FileText },
  { id: "inbox", label: "Inbox", icon: Inbox },
  { id: "profile", label: "Profile", icon: UserRound },
];


type Props = { isCollapsed: boolean; isDarkMode: boolean; account: Account };

export default function DashboardSidebar({ isCollapsed, isDarkMode, account }: Props) {
  const router = useRouter();
  const pathname = useDashboardPathname();
  return (
    <aside
      id="sidebar"
      className={`flex min-h-0 flex-col overflow-hidden border-r px-2 pt-8 pb-4 ${isDarkMode ? "border-zinc-800" : "border-zinc-200"
        }`}
    >
      <nav aria-label="Main navigation" className="min-h-0 flex-1 overflow-y-auto overscroll-contain">
        <ul className="space-y-5">
          {navigationItems.map((item) => {
            const Icon = item.icon;
            const href =
              item.id === "new-jobs"
              ? "/new-jobs"
              : item.id === "actions"
              ? "/actions"
              : item.id === "preferences"
              ? "/job-preferences"
              : item.id === "tracked-jobs"
              ? "/tracked-jobs"
              : item.id === "documents"
              ? "/documents"
              : item.id === "inbox"
              ? "/inbox"
              : item.id === "profile"
              ? "/profile"
              : null;
            const isActive =
                 href !== null &&
                 (pathname === href || pathname.startsWith(`${href}/`));
          
            return (
              <li key={item.id}>
                <button
                  type="button"
                  disabled={href === null}
                  onClick={() => {
                    if (href !== null) {
                    router.push(href);
  }
}}
                  title={isCollapsed ? item.label : undefined}
                  aria-label={item.label}
                  aria-current={isActive ? "page" : undefined}
                  className={`flex min-h-8 w-full items-center text-sm font-medium ${isCollapsed ? "justify-center px-0" : "gap-3 px-2 text-left"
                    } ${isActive
                      ? isDarkMode
                        ? "bg-zinc-800"
                        : "bg-zinc-200"
                      : isDarkMode
                        ? "hover:bg-zinc-800"
                        : "hover:bg-zinc-100"
                    } focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600`}
                >
                  <Icon size={18} className="shrink-0" aria-hidden="true" />
                  {!isCollapsed && (
                    <span className="min-w-0 truncate">{item.label}</span>
                  )}
                </button>
              </li>
            );
          })}
        </ul>
      </nav>
      <SidebarProfile isCollapsed={isCollapsed} isDarkMode={isDarkMode} account={account} />
    </aside>
  );
}
