"use client";

import type { ReactNode } from "react";
import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";

export default function PreferenceCard({
  labelledBy,
  children,
}: {
  labelledBy: string;
  children: ReactNode;
}) {
  const isDarkMode = useDashboardTheme();

  return (
    <section
      aria-labelledby={labelledBy}
      className={`min-w-0 rounded-2xl border p-5 sm:p-6 ${
        isDarkMode
          ? "border-zinc-800 bg-zinc-900"
          : "border-zinc-200 bg-white"
      }`}
    >
      {children}
    </section>
  );
}
