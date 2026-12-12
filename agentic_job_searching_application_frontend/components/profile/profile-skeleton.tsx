"use client";

import { useDashboardTheme } from "@/components/dashboard/dashboard-theme";
import { ShimmerStyles, shimmerBlock } from "@/components/ui/shimmer";

// Placeholder shown while the profile loads: the side panel and cards as shimmering blocks.
export default function ProfileSkeleton() {
  const dark = useDashboardTheme();
  const block = shimmerBlock(dark);
  const card = `rounded-2xl border p-5 sm:p-6 ${dark ? "border-zinc-800 bg-zinc-900" : "border-zinc-200 bg-white"}`;
  return (
    <div role="status" aria-busy="true" aria-label="Loading profile"
      className={`min-h-full p-4 sm:p-6 ${dark ? "bg-zinc-950" : "bg-zinc-50/60"}`}>
      <ShimmerStyles />
      <span className="sr-only">Loading profile…</span>
      <div className="mx-auto grid max-w-[1440px] items-start gap-5 lg:grid-cols-[260px_minmax(0,1fr)] xl:grid-cols-[300px_minmax(0,1fr)]">
        <div className={`${card} space-y-4`}>
          <div className={`mx-auto size-20 ${block}`} />
          <div className={`mx-auto h-5 w-32 ${block}`} />
          <div className={`mx-auto h-4 w-44 ${block}`} />
          <div className={`h-16 w-full ${block}`} />
          <div className={`h-16 w-full ${block}`} />
          <div className={`h-2 w-full ${block}`} />
        </div>
        <div className="min-w-0 space-y-5">
          <div className={`${card} flex items-center justify-between gap-4`}>
            <div className="space-y-3"><div className={`h-5 w-56 ${block}`} /><div className={`h-4 w-72 ${block}`} /></div>
            <div className={`h-10 w-36 ${block}`} />
          </div>
          {[3, 2, 4, 3].map((lines, index) => (
            <div key={index} className={`${card} space-y-4`}>
              <div className={`h-5 w-36 ${block}`} />
              {Array.from({ length: lines }, (_, line) => (
                <div key={line} className={`h-4 ${line % 2 ? "w-2/3" : "w-full"} ${block}`} />
              ))}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
